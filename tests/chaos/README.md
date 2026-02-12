# Chaos Engineering Tests

## Overview

Chaos engineering tests validate system resilience by intentionally injecting failures.

## Tools

### Recommended: Chaos Toolkit

Chaos Toolkit is a Python-based tool for chaos engineering experiments.

### Installation

```bash
pip install chaostoolkit chaostoolkit-kubernetes chaostoolkit-docker
```

## Test Scenarios

### 1. Service Failure
- Stop a service
- Verify circuit breaker opens
- Verify graceful degradation
- Restore service
- Verify recovery

### 2. Database Failure
- Stop database
- Verify circuit breaker opens
- Verify error handling
- Restore database
- Verify recovery

### 3. RabbitMQ Failure
- Stop RabbitMQ
- Verify circuit breaker opens
- Verify message queuing
- Restore RabbitMQ
- Verify message processing resumes

### 4. Network Partition
- Block network between services
- Verify behavior
- Restore network
- Verify recovery

### 5. Resource Exhaustion
- Limit CPU/memory
- Verify behavior
- Restore resources
- Verify recovery

## Running Tests

### Docker Compose

```bash
# Stop service
docker-compose stop workout-ingest-service

# Wait for circuit breaker to open
sleep 30

# Verify circuit breaker state (check logs)
docker-compose logs workout-ingest-service | grep "circuit breaker"

# Restore service
docker-compose start workout-ingest-service

# Wait for recovery
sleep 30

# Verify recovery (check logs)
docker-compose logs workout-ingest-service | grep "circuit breaker"
```

### Kubernetes

```bash
# Delete pod (will be recreated)
kubectl delete pod <pod-name> -n fitness-platform

# Scale down service
kubectl scale deployment workout-ingest-service --replicas=0 -n fitness-platform

# Scale up service
kubectl scale deployment workout-ingest-service --replicas=1 -n fitness-platform
```

## Manual Chaos Tests

### Test 1: Circuit Breaker Opening

```bash
# 1. Stop RabbitMQ
docker-compose stop rabbitmq

# 2. Submit 5 workouts (will fail)
for i in {1..5}; do
  curl -X POST http://localhost:8010/api/workouts/submit \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"activity_type":"running","duration_minutes":30}'
done

# 3. Check logs for circuit breaker opening
docker-compose logs workout-ingest-service | grep "circuit breaker opened"

# 4. Submit another workout (should fail fast)
curl -X POST http://localhost:8010/api/workouts/submit \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"activity_type":"running","duration_minutes":30}'

# 5. Restore RabbitMQ
docker-compose start rabbitmq

# 6. Wait 30 seconds for recovery
sleep 30

# 7. Submit workout (should succeed)
curl -X POST http://localhost:8010/api/workouts/submit \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"activity_type":"running","duration_minutes":30}'
```

### Test 2: Rate Limiting

```bash
# Submit 60+ requests in one minute
for i in {1..70}; do
  curl -X POST http://localhost:8012/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com","password":"password123"}'
  sleep 1
done

# Should receive HTTP 429 after 30 requests
```

### Test 3: Database Failure

```bash
# 1. Stop database
docker-compose stop postgres-workout

# 2. Make request (should timeout)
curl http://localhost:8010/health

# 3. Check logs for circuit breaker
docker-compose logs workout-ingest-service | grep "circuit breaker"

# 4. Restore database
docker-compose start postgres-workout

# 5. Wait for recovery
sleep 30

# 6. Verify service recovers
curl http://localhost:8010/health
```

## Best Practices

1. **Start Small**: Begin with non-critical services
2. **Monitor Closely**: Watch logs and metrics
3. **Have Rollback Plan**: Know how to restore quickly
4. **Test in Staging First**: Never test in production initially
5. **Document Results**: Record what happened
6. **Automate**: Use tools for repeatable tests

## Alternative Tools

- **Chaos Monkey**: Netflix's chaos engineering tool
- **Litmus**: Kubernetes-native chaos engineering
- **Gremlin**: Commercial chaos engineering platform

## Resources

- [Chaos Toolkit Documentation](https://chaostoolkit.org/)
- [Chaos Engineering Principles](https://principlesofchaos.org/)

