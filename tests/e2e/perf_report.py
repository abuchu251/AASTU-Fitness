import argparse
import asyncio
import csv
import os
import statistics
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple

import httpx


DEFAULT_BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost")
DEFAULT_TIMEOUT_S = float(os.getenv("E2E_TIMEOUT_S", "30"))
DEFAULT_PROPAGATION_TIMEOUT_S = float(os.getenv("E2E_PROPAGATION_TIMEOUT_S", "20"))
DEFAULT_ITERATIONS = int(os.getenv("E2E_ITERATIONS", "5"))


@dataclass
class IterationResult:
    iteration: int
    ok: bool
    error: Optional[str]

    register_ms: Optional[float]
    login_ms: Optional[float]
    me_ms: Optional[float]
    submit_workout_ms: Optional[float]

    workout_status: Optional[str]
    workout_id: Optional[str]

    achievement_propagation_ms: Optional[float]
    leaderboard_propagation_ms: Optional[float]
    notification_propagation_ms: Optional[float]

    total_iteration_ms: Optional[float]

    retries: int


def _now_ms() -> float:
    return time.perf_counter() * 1000.0


async def _request_with_retries(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    retries: int,
    retry_backoff_s: float,
    **kwargs: Any,
) -> Tuple[httpx.Response, int, float]:
    attempt = 0
    last_exc: Optional[Exception] = None
    start = _now_ms()

    while attempt <= retries:
        try:
            resp = await client.request(method, url, **kwargs)
            if resp.status_code >= 500:
                raise httpx.HTTPStatusError(
                    f"Server error status={resp.status_code}", request=resp.request, response=resp
                )
            elapsed = _now_ms() - start
            return resp, attempt, elapsed
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            last_exc = e
            if attempt >= retries:
                break
            await asyncio.sleep(retry_backoff_s * (2**attempt))
            attempt += 1

    elapsed = _now_ms() - start
    raise RuntimeError(f"Request failed after retries: {method} {url}: {last_exc}")


async def _poll_until(
    predicate,
    timeout_s: float,
    interval_s: float = 0.5,
) -> float:
    start = time.perf_counter()
    while True:
        if await predicate():
            return (time.perf_counter() - start) * 1000.0
        if (time.perf_counter() - start) > timeout_s:
            raise TimeoutError("Timed out waiting for async propagation")
        await asyncio.sleep(interval_s)


def _safe_mean(values: List[Optional[float]]) -> Optional[float]:
    xs = [v for v in values if v is not None]
    return statistics.mean(xs) if xs else None


def _safe_p95(values: List[Optional[float]]) -> Optional[float]:
    xs = sorted(v for v in values if v is not None)
    if not xs:
        return None
    # nearest-rank p95
    k = max(0, int(round(0.95 * len(xs) + 0.5)) - 1)
    k = min(k, len(xs) - 1)
    return xs[k]


def _fmt_ms(v: Optional[float]) -> str:
    if v is None:
        return "-"
    return f"{v:.0f}"


def _bool_to_str(v: bool) -> str:
    return "PASS" if v else "FAIL"


async def run_iteration(
    base_url: str,
    timeout_s: float,
    propagation_timeout_s: float,
    iteration: int,
    max_retries: int,
    retry_backoff_s: float,
) -> IterationResult:
    t0 = _now_ms()

    email = f"e2e_perf_{uuid.uuid4().hex[:10]}@example.com"
    password = "TestPassword123!"

    retries_used_total = 0

    async with httpx.AsyncClient(base_url=base_url, timeout=timeout_s) as c:
        try:
            # Register
            resp, retries_used, register_elapsed = await _request_with_retries(
                c,
                "POST",
                "/api/v1/auth/register",
                retries=max_retries,
                retry_backoff_s=retry_backoff_s,
                json={"email": email, "password": password, "name": "E2E Perf", "role": "employee"},
            )
            retries_used_total += retries_used
            if resp.status_code not in (200, 201):
                raise RuntimeError(f"register failed: {resp.status_code} {resp.text}")

            # Login
            resp, retries_used, login_elapsed = await _request_with_retries(
                c,
                "POST",
                "/api/v1/auth/login",
                retries=max_retries,
                retry_backoff_s=retry_backoff_s,
                json={"email": email, "password": password},
            )
            retries_used_total += retries_used
            if resp.status_code != 200:
                raise RuntimeError(f"login failed: {resp.status_code} {resp.text}")
            token = resp.json().get("access_token")
            if not token:
                raise RuntimeError("login returned no access_token")

            headers = {"Authorization": f"Bearer {token}"}

            # /me
            resp, retries_used, me_elapsed = await _request_with_retries(
                c,
                "GET",
                "/api/v1/auth/me",
                retries=max_retries,
                retry_backoff_s=retry_backoff_s,
                headers=headers,
            )
            retries_used_total += retries_used
            if resp.status_code != 200:
                raise RuntimeError(f"me failed: {resp.status_code} {resp.text}")
            user_id = resp.json().get("user_id")
            if not user_id:
                raise RuntimeError("/me returned no user_id")

            # Submit workout (personal) (should auto-approve)
            workout_payload = {
                "userId": user_id,
                "type": "running",
                "duration": 30,
                "distance": 5,
                "calories": 300,
                "category": "personal",
            }

            resp, retries_used, submit_elapsed = await _request_with_retries(
                c,
                "POST",
                "/api/v1/workouts/submit",
                retries=max_retries,
                retry_backoff_s=retry_backoff_s,
                headers={**headers, "Content-Type": "application/json"},
                json=workout_payload,
            )
            retries_used_total += retries_used
            if resp.status_code not in (200, 201):
                raise RuntimeError(f"submit failed: {resp.status_code} {resp.text}")
            submit_json = resp.json()
            workout_id = submit_json.get("workoutId") or submit_json.get("workout_id")
            workout_status = submit_json.get("status")

            # Poll for achievement / leaderboard / notification propagation
            # (these are async via RabbitMQ)
            async def has_achievement() -> bool:
                r = await c.get(f"/api/v1/achievements/{user_id}")
                if r.status_code != 200:
                    return False
                data = r.json()
                return isinstance(data, list) and len(data) > 0

            async def has_leaderboard_entry() -> bool:
                r = await c.get("/api/v1/leaderboard/top", params={"n": 100})
                if r.status_code != 200:
                    return False
                data = r.json()
                return any(isinstance(e, dict) and e.get("user_id") == user_id for e in data)

            async def has_notification() -> bool:
                r = await c.get(f"/api/v1/notifications/{user_id}", params={"limit": 50}, headers=headers)
                if r.status_code != 200:
                    return False
                data = r.json()
                if not isinstance(data, list):
                    return False
                if workout_id:
                    for n in data:
                        payload = n.get("payload") if isinstance(n, dict) else None
                        if isinstance(payload, dict) and payload.get("workoutId") == workout_id:
                            return True
                # fallback: any notification exists
                return len(data) > 0

            achievement_prop = await _poll_until(has_achievement, timeout_s=propagation_timeout_s)
            leaderboard_prop = await _poll_until(has_leaderboard_entry, timeout_s=propagation_timeout_s)
            notification_prop = await _poll_until(has_notification, timeout_s=propagation_timeout_s)

            total_elapsed = _now_ms() - t0

            return IterationResult(
                iteration=iteration,
                ok=True,
                error=None,
                register_ms=register_elapsed,
                login_ms=login_elapsed,
                me_ms=me_elapsed,
                submit_workout_ms=submit_elapsed,
                workout_status=workout_status,
                workout_id=workout_id,
                achievement_propagation_ms=achievement_prop,
                leaderboard_propagation_ms=leaderboard_prop,
                notification_propagation_ms=notification_prop,
                total_iteration_ms=total_elapsed,
                retries=retries_used_total,
            )
        except Exception as e:
            total_elapsed = _now_ms() - t0
            return IterationResult(
                iteration=iteration,
                ok=False,
                error=str(e),
                register_ms=None,
                login_ms=None,
                me_ms=None,
                submit_workout_ms=None,
                workout_status=None,
                workout_id=None,
                achievement_propagation_ms=None,
                leaderboard_propagation_ms=None,
                notification_propagation_ms=None,
                total_iteration_ms=total_elapsed,
                retries=retries_used_total,
            )


def render_markdown_summary(results: List[IterationResult]) -> str:
    ok_count = sum(1 for r in results if r.ok)
    fail_count = len(results) - ok_count
    success_rate = (ok_count / len(results) * 100.0) if results else 0.0

    register = [r.register_ms for r in results if r.ok]
    login = [r.login_ms for r in results if r.ok]
    submit = [r.submit_workout_ms for r in results if r.ok]
    ach = [r.achievement_propagation_ms for r in results if r.ok]
    lb = [r.leaderboard_propagation_ms for r in results if r.ok]
    notif = [r.notification_propagation_ms for r in results if r.ok]
    total = [r.total_iteration_ms for r in results if r.ok]

    total_retries = sum(r.retries for r in results)

    lines: List[str] = []
    lines.append("# E2E Performance & Resilience Report")
    lines.append("")
    lines.append(f"- Runs: **{len(results)}**")
    lines.append(f"- Passed: **{ok_count}**")
    lines.append(f"- Failed: **{fail_count}**")
    lines.append(f"- Success rate: **{success_rate:.1f}%**")
    lines.append(f"- Total retries observed (client-side): **{total_retries}**")
    lines.append("")

    lines.append("## Summary Table (ms)")
    lines.append("")
    lines.append("| Metric | Mean | P95 |")
    lines.append("|---|---:|---:|")
    lines.append(f"| Register | {_fmt_ms(_safe_mean(register))} | {_fmt_ms(_safe_p95(register))} |")
    lines.append(f"| Login | {_fmt_ms(_safe_mean(login))} | {_fmt_ms(_safe_p95(login))} |")
    lines.append(f"| Submit workout | {_fmt_ms(_safe_mean(submit))} | {_fmt_ms(_safe_p95(submit))} |")
    lines.append(f"| Achievement propagation | {_fmt_ms(_safe_mean(ach))} | {_fmt_ms(_safe_p95(ach))} |")
    lines.append(f"| Leaderboard propagation | {_fmt_ms(_safe_mean(lb))} | {_fmt_ms(_safe_p95(lb))} |")
    lines.append(f"| Notification propagation | {_fmt_ms(_safe_mean(notif))} | {_fmt_ms(_safe_p95(notif))} |")
    lines.append(f"| Total iteration | {_fmt_ms(_safe_mean(total))} | {_fmt_ms(_safe_p95(total))} |")
    lines.append("")

    lines.append("## Per-Run Results")
    lines.append("")
    lines.append(
        "| Run | Result | Retries | Register | Login | Submit | Ach Prop | LB Prop | Notif Prop | Total | Error |"
    )
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in results:
        lines.append(
            "| "
            + f"{r.iteration} | {_bool_to_str(r.ok)} | {r.retries} | "
            + f"{_fmt_ms(r.register_ms)} | {_fmt_ms(r.login_ms)} | {_fmt_ms(r.submit_workout_ms)} | "
            + f"{_fmt_ms(r.achievement_propagation_ms)} | {_fmt_ms(r.leaderboard_propagation_ms)} | {_fmt_ms(r.notification_propagation_ms)} | "
            + f"{_fmt_ms(r.total_iteration_ms)} | {r.error or ''} |"
        )

    return "\n".join(lines) + "\n"


def write_csv(path: str, results: List[IterationResult]) -> None:
    fieldnames = list(asdict(results[0]).keys()) if results else list(asdict(IterationResult(0, False, None, None, None, None, None, None, None, None, None, None, None, 0)).keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in results:
            w.writerow(asdict(r))


async def main_async() -> int:
    p = argparse.ArgumentParser(description="Run E2E perf/resilience report against a running deployment")
    p.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Base URL (gateway). Default: http://localhost")
    p.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    p.add_argument("--timeout-s", type=float, default=DEFAULT_TIMEOUT_S)
    p.add_argument("--propagation-timeout-s", type=float, default=DEFAULT_PROPAGATION_TIMEOUT_S)
    p.add_argument("--retries", type=int, default=2, help="Client-side retries for transient failures")
    p.add_argument("--retry-backoff-s", type=float, default=0.5)
    p.add_argument("--out-md", default="tests/e2e/perf_report.md")
    p.add_argument("--out-csv", default="tests/e2e/perf_report.csv")
    args = p.parse_args()

    results: List[IterationResult] = []
    for i in range(1, args.iterations + 1):
        r = await run_iteration(
            base_url=args.base_url,
            timeout_s=args.timeout_s,
            propagation_timeout_s=args.propagation_timeout_s,
            iteration=i,
            max_retries=args.retries,
            retry_backoff_s=args.retry_backoff_s,
        )
        results.append(r)

    md = render_markdown_summary(results)

    os.makedirs(os.path.dirname(args.out_md), exist_ok=True)
    with open(args.out_md, "w", encoding="utf-8") as f:
        f.write(md)

    write_csv(args.out_csv, results)

    print(md)

    return 0 if all(r.ok for r in results) else 1


def main() -> None:
    raise SystemExit(asyncio.run(main_async()))


if __name__ == "__main__":
    main()
