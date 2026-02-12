# Operations Guide

## Table of Contents
1. [Monitoring](#monitoring)
2. [Alerting](#alerting)
3. [Backup & Restore](#backup--restore)
4. [Disaster Recovery](#disaster-recovery)
5. [Scaling](#scaling)
6. [Performance Tuning](#performance-tuning)
7. [Maintenance](#maintenance)

---

## Monitoring

### Health Checks

All services expose `/health` endpoints:

```bash
# Check all services
curl http://localhost:8012/health  # Auth
curl http://localhost:8010/health  # Workout
curl http://localhost:8011/health  # Achievement
curl http://localhost:8020/health  # Leaderboard
curl http://localhost:8030/health  # Notification
```

### Kubernetes Health Checks

Services have liveness and readiness probes configured:

```bash
# Check pod health
kubectl get pods -n fitness-platform

# Describe pod for health check status
kubectl describe pod <pod-name> -n fitness-platform
```

### Log Monitoring

```bash
# Docker Compose
docker-compose logs -f service-name

# Kubernetes
kubectl logs -f deployment/service-name -n fitness-platform

# Filter logs
docker-compose logs service-name | grep ERROR
kubectl logs deployment/service-name -n fitness-platform | grep "circuit breaker"
```

### Key Metrics to Monitor

1. **Circuit Breaker State**
   - Check logs for state transitions
   - Monitor failure counts
   - Track recovery times

2. **Rate Limiting**
   - Monitor HTTP 429 responses
   - Track request rates per service

3. **Database Performance**
   - Connection pool usage
   - Query execution times
   - Failed connections

4. **RabbitMQ**
   - Queue depths
   - Message rates
   - Consumer lag
   - DLQ message count

5. **Service Performance**
   - Response times
   - Error rates
   - Request throughput

---

## Alerting

### Recommended Alerts

#### Critical Alerts
- Circuit breaker opened for >5 minutes
- Database connection failures >10 in 1 minute
- RabbitMQ connection failures
- Service health check failures >3 consecutive
- DLQ message count >100

#### Warning Alerts
- High error rate (>5% of requests)
- Slow response times (>2 seconds p95)
- High queue depth (>1000 messages)
- High CPU usage (>80%)
- High memory usage (>85%)

### Setting Up Alerts

#### Using Kubernetes
```yaml
# Example Prometheus alert rule
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: fitness-platform-alerts
spec:
  groups:
  - name: fitness-platform
    rules:
    - alert: CircuitBreakerOpen
      expr: circuit_breaker_state{state="open"} == 1
      for: 5m
      annotations:
        summary: "Circuit breaker is open"
```

---

## Backup & Restore

### Database Backups

#### Manual Backup
```bash
# Backup single database
docker exec postgres-workout pg_dump -U postgres workoutdb > backup-workout-$(date +%Y%m%d).sql

# Backup all databases
for db in workoutdb achievementdb leaderboarddb notificationdb authdb; do
  docker exec postgres-${db%%db} pg_dump -U postgres $db > backup-${db}-$(date +%Y%m%d).sql
done
```

#### Kubernetes Backup
```bash
# Backup using kubectl
kubectl exec -n fitness-platform postgres-workout-0 -- \
  pg_dump -U postgres workoutdb > backup-workout-$(date +%Y%m%d).sql
```

#### Automated Backups
Create a cron job or Kubernetes CronJob:

```yaml
# k8s/backups/cronjob.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: database-backup
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15-alpine
            command:
            - /bin/sh
            - -c
            - |
              pg_dump -h postgres-workout -U postgres workoutdb > /backup/workout-$(date +%Y%m%d).sql
            volumeMounts:
            - name: backup-storage
              mountPath: /backup
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: backup-storage
```

### Restore Database

```bash
# Restore from backup
docker exec -i postgres-workout psql -U postgres workoutdb < backup-workout-20240101.sql

# Kubernetes
kubectl exec -i -n fitness-platform postgres-workout-0 -- \
  psql -U postgres workoutdb < backup-workout-20240101.sql
```

### RabbitMQ Backup

```bash
# Export definitions
docker exec rabbitmq-broker rabbitmqctl export_definitions /tmp/definitions.json

# Copy out
docker cp rabbitmq-broker:/tmp/definitions.json ./rabbitmq-definitions.json
```

### Restore RabbitMQ

```bash
# Copy definitions in
docker cp ./rabbitmq-definitions.json rabbitmq-broker:/tmp/definitions.json

# Import
docker exec rabbitmq-broker rabbitmqctl import_definitions /tmp/definitions.json
```

---

## Disaster Recovery

### Recovery Procedures

#### Complete System Failure

1. **Restore Infrastructure**
   ```bash
   # Start databases
   docker-compose up -d postgres-workout postgres-auth ...
   
   # Restore databases from backups
   # (see Backup & Restore section)
   
   # Start RabbitMQ
   docker-compose up -d rabbitmq
   
   # Restore RabbitMQ definitions
   ```

2. **Start Services**
   ```bash
   docker-compose up -d
   ```

3. **Verify Health**
   ```bash
   # Check all health endpoints
   # Verify circuit breakers are closed
   # Check RabbitMQ queues
   ```

#### Database Corruption

1. Stop affected service
2. Restore database from backup
3. Verify data integrity
4. Restart service
5. Monitor for errors

#### RabbitMQ Failure

1. Stop consuming services
2. Restore RabbitMQ from backup
3. Verify queues and exchanges
4. Restart consuming services
5. Monitor message processing

### Recovery Time Objectives (RTO)

- **Critical Services**: 15 minutes
- **Non-Critical Services**: 1 hour
- **Full System**: 2 hours

### Recovery Point Objectives (RPO)

- **Databases**: 24 hours (daily backups)
- **RabbitMQ**: 1 hour (if persistent)
- **Application State**: Real-time (event-driven)

---

## Scaling

### Horizontal Scaling

#### Docker Compose
```bash
# Scale service
docker-compose up -d --scale workout-ingest-service=3
```

#### Kubernetes
```bash
# Scale deployment
kubectl scale deployment workout-ingest-service --replicas=3 -n fitness-platform

# Auto-scaling (HPA)
kubectl autoscale deployment workout-ingest-service \
  --min=2 --max=10 --cpu-percent=70 -n fitness-platform
```

### Vertical Scaling

#### Increase Resources
```yaml
# Update deployment
resources:
  requests:
    memory: "512Mi"
    cpu: "500m"
  limits:
    memory: "1Gi"
    cpu: "1000m"
```

### Database Scaling

- **Read Replicas**: For read-heavy workloads
- **Connection Pooling**: Increase pool size
- **Query Optimization**: Add indexes

### RabbitMQ Scaling

- **Clustering**: Multiple RabbitMQ nodes
- **Queue Sharding**: Distribute queues
- **Consumer Scaling**: Multiple consumers per queue

---

## Performance Tuning

### Database Optimization

1. **Add Indexes**
   ```sql
   CREATE INDEX idx_user_id ON workouts(user_id);
   CREATE INDEX idx_created_at ON workouts(created_at);
   ```

2. **Connection Pooling**
   ```python
   engine = create_async_engine(
       DATABASE_URL,
       pool_size=20,
       max_overflow=10,
       pool_pre_ping=True
   )
   ```

3. **Query Optimization**
   - Use `select()` instead of loading all columns
   - Add `limit()` for pagination
   - Use `join()` instead of N+1 queries

### RabbitMQ Optimization

1. **Prefetch Count**
   ```python
   await channel.set_qos(prefetch_count=10)
   ```

2. **Message Batching**
   - Batch multiple messages
   - Reduce network overhead

3. **Queue Configuration**
   - Use durable queues
   - Set TTL for messages
   - Configure max length

### Service Optimization

1. **Async Operations**
   - Use async/await for I/O
   - Parallel processing where possible

2. **Caching**
   - Cache frequently accessed data
   - Use Redis for caching

3. **Response Compression**
   - Enable gzip compression
   - Reduce payload size

---

## Maintenance

### Regular Maintenance Tasks

#### Daily
- Check service health
- Review error logs
- Monitor DLQ messages

#### Weekly
- Review performance metrics
- Check database sizes
- Review circuit breaker states

#### Monthly
- Database maintenance (VACUUM, ANALYZE)
- Review and update dependencies
- Security updates
- Backup verification

### Database Maintenance

```sql
-- Vacuum database
VACUUM ANALYZE;

-- Check table sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Service Updates

1. **Update Code**
   ```bash
   git pull
   docker-compose build service-name
   docker-compose up -d service-name
   ```

2. **Rolling Update (Kubernetes)**
   ```bash
   kubectl set image deployment/service-name \
     service-name=image:new-tag -n fitness-platform
   ```

3. **Rollback**
   ```bash
   kubectl rollout undo deployment/service-name -n fitness-platform
   ```

---

## Troubleshooting

See `docs/TROUBLESHOOTING.md` for detailed troubleshooting guide.

---

## Emergency Contacts

- **On-Call Engineer**: [Contact Info]
- **Database Admin**: [Contact Info]
- **DevOps Team**: [Contact Info]

---

## Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [PostgreSQL Administration](https://www.postgresql.org/docs/current/admin.html)
- [RabbitMQ Management](https://www.rabbitmq.com/management.html)

