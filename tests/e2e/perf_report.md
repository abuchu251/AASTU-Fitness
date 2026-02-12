# E2E Performance & Resilience Report

- Runs: **10**
- Passed: **10**
- Failed: **0**
- Success rate: **100.0%**
- Total retries observed (client-side): **0**

## Summary Table (ms)

| Metric | Mean | P95 |
|---|---:|---:|
| Register | 728 | 970 |
| Login | 607 | 691 |
| Submit workout | 674 | 952 |
| Achievement propagation | 19 | 70 |
| Leaderboard propagation | 338 | 616 |
| Notification propagation | 25 | 153 |
| Total iteration | 2984 | 3294 |

## Per-Run Results

| Run | Result | Retries | Register | Login | Submit | Ach Prop | LB Prop | Notif Prop | Total | Error |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | PASS | 0 | 970 | 668 | 729 | 17 | 16 | 153 | 3294 |  |
| 2 | PASS | 0 | 851 | 691 | 342 | 70 | 10 | 8 | 2508 |  |
| 3 | PASS | 0 | 779 | 553 | 952 | 18 | 10 | 8 | 2842 |  |
| 4 | PASS | 0 | 636 | 549 | 735 | 18 | 576 | 9 | 3092 |  |
| 5 | PASS | 0 | 658 | 630 | 792 | 9 | 616 | 16 | 3292 |  |
| 6 | PASS | 0 | 693 | 656 | 495 | 10 | 539 | 8 | 2994 |  |
| 7 | PASS | 0 | 744 | 643 | 646 | 9 | 534 | 9 | 3143 |  |
| 8 | PASS | 0 | 575 | 536 | 712 | 17 | 529 | 11 | 3008 |  |
| 9 | PASS | 0 | 687 | 564 | 609 | 17 | 14 | 14 | 2575 |  |
| 10 | PASS | 0 | 682 | 574 | 724 | 9 | 538 | 13 | 3091 |  |
