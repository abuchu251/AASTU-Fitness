# Runbooks - Common Operations

## Table of Contents
1. [Service Management](#service-management)
2. [Database Operations](#database-operations)
3. [RabbitMQ Operations](#rabbitmq-operations)
4. [Troubleshooting](#troubleshooting)
5. [Deployment](#deployment)

---

## Service Management

### Restart a Service

#### Docker Compose
```bash
# Restart single service
docker-compose restart service-name

# Restart all services
docker-compose restart
```

#### Kubernetes
```bash
# Restart deployment
kubectl rollout restart deployment/service-name -n fitness-platform

# Delete pod (will be recreated)
kubectl delete pod <pod-name> -n fitness-platform
```

### Scale a Service

#### Docker Compose
```bash
docker-compose up -d --scale workout-ingest-service=3
```

#### Kubernetes
```bash
kubectl scale deployment workout-ingest-service --replicas=3 -n fitness-platform
```

### View Service Logs

#### Docker Compose
```bash
# All logs
docker-compose logs -f service-name

# Last 100 lines
docker-compose logs --tail=100 service-name

# Filter errors
docker-compose logs service-name | grep ERROR
```

#### Kubernetes
```bash
# Pod logs
kubectl logs -f deployment/service-name -n fitness-platform

# Previous pod logs (if crashed)
kubectl logs --previous deployment/service-name -n fitness-platform

# All pods
kubectl logs -l app=service-name -n fitness-platform
```

### Check Service Health

```bash
# Health check
curl http://localhost:8010/health

# Kubernetes
kubectl get pods -n fitness-platform
kubectl describe pod <pod-name> -n fitness-platform
```

---

## Database Operations

### Connect to Database

```bash
# Docker Compose
docker exec -it postgres-workout psql -U postgres -d workoutdb

# Kubernetes
kubectl exec -it postgres-workout-0 -n fitness-platform -- \
  psql -U postgres -d workoutdb
```

### Run Database Migrations

```bash
# Docker Compose
docker exec -it workout-ingest-service alembic upgrade head

# Kubernetes
kubectl exec -it deployment/workout-ingest-service -n fitness-platform -- \
  alembic upgrade head
```

### Backup Database

```bash
# Single database
docker exec postgres-workout pg_dump -U postgres workoutdb > backup.sql

# All databases
for service in workout achievement leaderboard notification auth; do
  docker exec postgres-${service} pg_dump -U postgres ${service}db > backup-${service}.sql
done
```

### Restore Database

```bash
docker exec -i postgres-workout psql -U postgres workoutdb < backup.sql
```

### Clear Database (Development Only)

```bash
# WARNING: This deletes all data!
docker exec postgres-workout psql -U postgres workoutdb -c \
  "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
```

---

## RabbitMQ Operations

### Access Management UI

```bash
# Browser: http://localhost:15672
# Username: admin
# Password: admin
```

### View Queues

```bash
# Via Management UI
# Or via CLI
docker exec rabbitmq-broker rabbitmqctl list_queues
```

### View Exchanges

```bash
docker exec rabbitmq-broker rabbitmqctl list_exchanges
```

### Clear Queue (Development Only)

```bash
# WARNING: This deletes all messages!
docker exec rabbitmq-broker rabbitmqctl purge_queue queue-name
```

### View Dead Letter Queue

```bash
# Via Management UI: Queues → DLQ
# Or check queue depth
docker exec rabbitmq-broker rabbitmqctl list_queues name messages
```

### Reset RabbitMQ (Development Only)

```bash
# WARNING: This deletes all data!
docker-compose stop rabbitmq
docker volume rm event_driven_fitness_platform_new_rabbitmq-data
docker-compose up -d rabbitmq
```

---

## Troubleshooting

### Service Won't Start

1. **Check Logs**
   ```bash
   docker-compose logs service-name
   ```

2. **Check Dependencies**
   ```bash
   # Is database running?
   docker-compose ps postgres-service
   
   # Is RabbitMQ running?
   docker-compose ps rabbitmq
   ```

3. **Check Port Conflicts**
   ```bash
   # Windows
   netstat -ano | findstr :8010
   
   # Linux/Mac
   lsof -i :8010
   ```

### Database Connection Errors

1. **Check Database Status**
   ```bash
   docker-compose ps postgres-workout
   ```

2. **Check Connection String**
   ```bash
   docker-compose exec workout-ingest-service env | grep DB_URL
   ```

3. **Test Connection**
   ```bash
   docker exec postgres-workout psql -U postgres -d workoutdb -c "SELECT 1;"
   ```

### RabbitMQ Connection Errors

1. **Check RabbitMQ Status**
   ```bash
   docker-compose ps rabbitmq
   docker-compose logs rabbitmq | tail -20
   ```

2. **Check Connection**
   ```bash
   docker exec rabbitmq-broker rabbitmqctl status
   ```

3. **Check Circuit Breaker**
   ```bash
   docker-compose logs service-name | grep "circuit breaker"
   ```

### High Error Rate

1. **Check Service Logs**
   ```bash
   docker-compose logs service-name | grep ERROR
   ```

2. **Check Circuit Breaker State**
   ```bash
   docker-compose logs service-name | grep "circuit"
   ```

3. **Check Database Performance**
   ```bash
   docker exec postgres-workout psql -U postgres workoutdb -c \
     "SELECT * FROM pg_stat_activity;"
   ```

4. **Check RabbitMQ**
   ```bash
   # Queue depths
   docker exec rabbitmq-broker rabbitmqctl list_queues name messages
   
   # Consumer status
   docker exec rabbitmq-broker rabbitmqctl list_consumers
   ```

---

## Deployment

### Deploy to Kubernetes

```bash
# Apply all resources
kubectl apply -f k8s/

# Or use script
./k8s/scripts/deploy.sh
```

### Update Service

```bash
# Build new image
docker-compose build service-name

# Update Kubernetes
kubectl set image deployment/service-name \
  service-name=image:new-tag -n fitness-platform
```

### Rollback Deployment

```bash
kubectl rollout undo deployment/service-name -n fitness-platform
```

### Update Secrets

```bash
# Edit secret
kubectl edit secret app-secrets -n fitness-platform

# Restart pods to pick up new secret
kubectl rollout restart deployment/service-name -n fitness-platform
```

### Update ConfigMap

```bash
# Edit config
kubectl edit configmap app-config -n fitness-platform

# Restart pods
kubectl rollout restart deployment/service-name -n fitness-platform
```

---

## Emergency Procedures

### Complete System Failure

1. **Stop All Services**
   ```bash
   docker-compose down
   # or
   kubectl delete namespace fitness-platform
   ```

2. **Restore Databases**
   ```bash
   # Restore from backups (see Database Operations)
   ```

3. **Restart Services**
   ```bash
   docker-compose up -d
   # or
   kubectl apply -f k8s/
   ```

4. **Verify Health**
   ```bash
   # Check all health endpoints
   # Verify circuit breakers are closed
   ```

### Database Corruption

1. **Stop Affected Service**
   ```bash
   docker-compose stop service-name
   ```

2. **Restore from Backup**
   ```bash
   # See Database Operations → Restore
   ```

3. **Verify Data**
   ```bash
   docker exec postgres-service psql -U postgres servicedb -c \
     "SELECT COUNT(*) FROM table_name;"
   ```

4. **Restart Service**
   ```bash
   docker-compose start service-name
   ```

### RabbitMQ Message Loss

1. **Check DLQ**
   ```bash
   # View DLQ messages in Management UI
   ```

2. **Reprocess Messages**
   ```bash
   # Manual reprocessing from DLQ
   # Or restore from backup
   ```

---

## Quick Reference

### Common Commands

```bash
# Service status
docker-compose ps
kubectl get pods -n fitness-platform

# View logs
docker-compose logs -f service-name
kubectl logs -f deployment/service-name -n fitness-platform

# Restart
docker-compose restart service-name
kubectl rollout restart deployment/service-name -n fitness-platform

# Scale
docker-compose up -d --scale service-name=3
kubectl scale deployment/service-name --replicas=3 -n fitness-platform

# Health check
curl http://localhost:8010/health
kubectl get pods -n fitness-platform -o wide
```

---

## Support

For issues not covered here:
1. Check service logs
2. Review troubleshooting guide
3. Check circuit breaker state
4. Verify dependencies are running
5. Contact DevOps team

