# Troubleshooting Guide

## Table of Contents
1. [Common Errors](#common-errors)
2. [Service Issues](#service-issues)
3. [Database Issues](#database-issues)
4. [RabbitMQ Issues](#rabbitmq-issues)
5. [Network Issues](#network-issues)
6. [Performance Issues](#performance-issues)

---

## Common Errors

### "Circuit breaker is OPEN"

**Symptoms:**
- Requests fail immediately with `CircuitBreakerError`
- Logs show "Circuit breaker opened"

**Causes:**
- Service dependency is down (database, RabbitMQ)
- Too many failures in short time

**Solutions:**
1. **Check dependency status**
   ```bash
   docker-compose ps
   # Check if database/RabbitMQ is running
   ```

2. **Restore dependency**
   ```bash
   docker-compose start postgres-workout
   docker-compose start rabbitmq
   ```

3. **Wait for recovery**
   - Circuit automatically transitions to HALF_OPEN after 30 seconds
   - Next successful request will close circuit

4. **Manual reset** (if needed)
   - Restart the service
   - Circuit will reset to CLOSED

---

### "Rate limit exceeded"

**Symptoms:**
- HTTP 429 responses
- "Rate limit exceeded" error message

**Causes:**
- Too many requests in time window
- Possible abuse or misconfiguration

**Solutions:**
1. **Wait and retry**
   - Check `Retry-After` header
   - Wait specified time before retrying

2. **Check rate limit configuration**
   ```bash
   # Check environment variable
   docker-compose exec service-name env | grep RATE_LIMIT
   ```

3. **Adjust rate limits** (if legitimate high traffic)
   - Update `RATE_LIMIT_PER_MINUTE` environment variable
   - Restart service

---

### "Connection timeout"

**Symptoms:**
- Requests timeout after configured time
- "Connection timeout" errors in logs

**Causes:**
- Service is down or unreachable
- Network issues
- Service overloaded

**Solutions:**
1. **Check service status**
   ```bash
   docker-compose ps service-name
   curl http://localhost:8010/health
   ```

2. **Check service logs**
   ```bash
   docker-compose logs service-name | tail -50
   ```

3. **Check network**
   ```bash
   # Test connectivity
   docker-compose exec service-name ping database-service
   ```

4. **Increase timeout** (if service is slow but working)
   - Update timeout configuration
   - Restart service

---

## Service Issues

### Service Won't Start

**Checklist:**
1. **Check logs**
   ```bash
   docker-compose logs service-name
   ```

2. **Check dependencies**
   ```bash
   docker-compose ps
   # Ensure database and RabbitMQ are running
   ```

3. **Check port conflicts**
   ```bash
   # Windows
   netstat -ano | findstr :8010
   
   # Kill process if needed
   taskkill /PID <pid> /F
   ```

4. **Check environment variables**
   ```bash
   docker-compose config | grep -A 10 service-name
   ```

5. **Check Docker resources**
   ```bash
   docker stats
   # Ensure enough CPU/memory
   ```

**Common Fixes:**
- Restart Docker Desktop
- Free up disk space
- Increase Docker resources
- Check for port conflicts

---

### Service Crashes Repeatedly

**Checklist:**
1. **Check logs for errors**
   ```bash
   docker-compose logs service-name | grep -i error
   ```

2. **Check database connection**
   ```bash
   docker-compose exec service-name env | grep DB_URL
   docker exec postgres-service psql -U postgres -d servicedb -c "SELECT 1;"
   ```

3. **Check RabbitMQ connection**
   ```bash
   docker-compose exec service-name env | grep RABBITMQ
   docker exec rabbitmq-broker rabbitmqctl status
   ```

4. **Check resource limits**
   ```bash
   docker stats service-name
   # Check for OOM (Out of Memory)
   ```

**Common Fixes:**
- Fix database connection string
- Fix RabbitMQ connection
- Increase memory limits
- Fix code errors (check logs)

---

### Service Returns 500 Errors

**Checklist:**
1. **Check application logs**
   ```bash
   docker-compose logs service-name | grep -i "500\|error\|exception"
   ```

2. **Check database**
   ```bash
   # Test database connection
   docker exec postgres-service psql -U postgres -d servicedb -c "SELECT 1;"
   ```

3. **Check circuit breaker**
   ```bash
   docker-compose logs service-name | grep "circuit breaker"
   ```

4. **Check recent changes**
   ```bash
   git log --oneline -10
   ```

**Common Fixes:**
- Fix database connection issues
- Fix code bugs (from logs)
- Restart service
- Rollback recent changes

---

## Database Issues

### "Password authentication failed"

**Symptoms:**
- Connection errors
- "FATAL: password authentication failed"

**Solutions:**
1. **Check password in connection string**
   ```bash
   docker-compose exec service-name env | grep DB_URL
   ```

2. **Verify database password**
   ```bash
   # Default is "postgres"
   docker exec postgres-service psql -U postgres -d servicedb
   ```

3. **Reset password** (if needed)
   ```bash
   docker exec postgres-service psql -U postgres -c \
     "ALTER USER postgres WITH PASSWORD 'newpassword';"
   ```

4. **Update connection string**
   - Update in docker-compose.yml or environment variables
   - Restart service

---

### "Database connection timeout"

**Symptoms:**
- Timeout errors
- "Connection timeout" in logs

**Solutions:**
1. **Check database is running**
   ```bash
   docker-compose ps postgres-service
   ```

2. **Check database health**
   ```bash
   docker exec postgres-service pg_isready -U postgres
   ```

3. **Check connection pool**
   ```bash
   # May be exhausted
   # Check pool configuration in app/db.py
   ```

4. **Increase timeout** (if database is slow)
   ```python
   # In app/db.py
   DB_CONNECTION_TIMEOUT = 10  # Increase from 5
   ```

---

### "Table does not exist"

**Symptoms:**
- "relation does not exist" errors
- Missing tables in database

**Solutions:**
1. **Run migrations**
   ```bash
   docker exec service-name alembic upgrade head
   ```

2. **Initialize database**
   ```bash
   # Some services auto-create tables on startup
   docker-compose restart service-name
   ```

3. **Check migration status**
   ```bash
   docker exec service-name alembic current
   docker exec service-name alembic history
   ```

---

## RabbitMQ Issues

### "Connection refused"

**Symptoms:**
- "Connection refused" errors
- Cannot publish/consume messages

**Solutions:**
1. **Check RabbitMQ is running**
   ```bash
   docker-compose ps rabbitmq
   ```

2. **Check RabbitMQ logs**
   ```bash
   docker-compose logs rabbitmq | tail -50
   ```

3. **Check connection URL**
   ```bash
   docker-compose exec service-name env | grep RABBITMQ
   ```

4. **Test connection**
   ```bash
   # Via Management UI: http://localhost:15672
   # Or check status
   docker exec rabbitmq-broker rabbitmqctl status
   ```

---

### "No queues visible"

**Symptoms:**
- Queues not showing in Management UI
- Consumers not receiving messages

**Solutions:**
1. **Queues are created on first connection**
   - Start services that use RabbitMQ
   - Queues will be created automatically

2. **Check queue declaration**
   ```bash
   docker-compose logs service-name | grep "queue\|exchange"
   ```

3. **Manually create queue** (if needed)
   ```bash
   # Via Management UI or
   docker exec rabbitmq-broker rabbitmqctl declare queue queue-name durable=true
   ```

---

### "Messages stuck in queue"

**Symptoms:**
- Queue depth increasing
- Messages not being consumed

**Solutions:**
1. **Check consumer status**
   ```bash
   docker-compose logs consumer-service | grep -i "consume\|process"
   ```

2. **Check consumer is running**
   ```bash
   docker-compose ps consumer-service
   ```

3. **Check for errors**
   ```bash
   docker-compose logs consumer-service | grep -i error
   ```

4. **Restart consumer**
   ```bash
   docker-compose restart consumer-service
   ```

---

## Network Issues

### "Service unreachable"

**Symptoms:**
- Cannot connect to service
- Connection refused errors

**Solutions:**
1. **Check service is running**
   ```bash
   docker-compose ps
   ```

2. **Check port mapping**
   ```bash
   docker-compose ps
   # Verify ports are mapped correctly
   ```

3. **Check firewall**
   ```bash
   # Windows
   netsh advfirewall firewall show rule name=all
   ```

4. **Test connectivity**
   ```bash
   curl http://localhost:8010/health
   telnet localhost 8010
   ```

---

### "DNS resolution failed"

**Symptoms:**
- "Name or service not known" errors
- Cannot resolve service names

**Solutions:**
1. **Docker Compose**: Services use service names
   ```yaml
   # In docker-compose.yml
   # Service name is the hostname
   ```

2. **Kubernetes**: Use service DNS
   ```
   service-name.namespace.svc.cluster.local
   # Or short form: service-name (same namespace)
   ```

3. **Check network**
   ```bash
   docker network ls
   docker network inspect fitness-network
   ```

---

## Performance Issues

### Slow Response Times

**Checklist:**
1. **Check database performance**
   ```sql
   -- Check slow queries
   SELECT * FROM pg_stat_statements 
   ORDER BY mean_exec_time DESC LIMIT 10;
   ```

2. **Check connection pool**
   ```python
   # May be exhausted
   # Check pool size in app/db.py
   ```

3. **Check RabbitMQ**
   ```bash
   # Queue depths
   docker exec rabbitmq-broker rabbitmqctl list_queues name messages
   ```

4. **Check service resources**
   ```bash
   docker stats
   # Check CPU/memory usage
   ```

**Fixes:**
- Add database indexes
- Increase connection pool size
- Scale services horizontally
- Optimize queries
- Increase resources

---

### High Memory Usage

**Checklist:**
1. **Check service memory**
   ```bash
   docker stats service-name
   ```

2. **Check for memory leaks**
   ```bash
   # Monitor over time
   # Check if memory keeps increasing
   ```

3. **Check database connections**
   ```sql
   SELECT count(*) FROM pg_stat_activity;
   # Too many connections?
   ```

**Fixes:**
- Restart service periodically
- Fix memory leaks in code
- Increase memory limits
- Reduce connection pool size

---

### High CPU Usage

**Checklist:**
1. **Check service CPU**
   ```bash
   docker stats service-name
   ```

2. **Check for infinite loops**
   ```bash
   docker-compose logs service-name | grep -i "loop\|while\|for"
   ```

3. **Check database queries**
   ```sql
   -- Expensive queries
   SELECT * FROM pg_stat_statements 
   ORDER BY total_exec_time DESC LIMIT 10;
   ```

**Fixes:**
- Optimize code
- Add database indexes
- Scale services
- Increase CPU limits

---

## Debugging Tips

### Enable Debug Logging

```python
# In service code
import logging
logging.basicConfig(level=logging.DEBUG)
```

### View Real-time Logs

```bash
# Follow logs
docker-compose logs -f service-name

# Filter
docker-compose logs service-name | grep "ERROR\|WARNING"
```

### Test Service Locally

```bash
# Run service outside Docker
cd service-name
python -m uvicorn main:app --reload --port 8010
```

### Use Interactive Debugger

```python
# Add breakpoint
import pdb; pdb.set_trace()

# Or use IDE debugger
```

---

## Getting Help

1. **Check Logs**: Always start with service logs
2. **Check Health**: Verify all services are healthy
3. **Check Dependencies**: Ensure databases/RabbitMQ are running
4. **Check Configuration**: Verify environment variables
5. **Check Recent Changes**: Review git history
6. **Search Documentation**: Check this guide and README files
7. **Contact Team**: Reach out to DevOps or development team

---

## Quick Diagnostic Commands

```bash
# System overview
docker-compose ps
kubectl get pods -n fitness-platform

# Service health
curl http://localhost:8010/health
kubectl get pods -n fitness-platform -o wide

# Recent errors
docker-compose logs --tail=100 | grep ERROR
kubectl logs --tail=100 deployment/service-name -n fitness-platform | grep ERROR

# Resource usage
docker stats
kubectl top pods -n fitness-platform

# Network connectivity
docker network inspect fitness-network
kubectl get svc -n fitness-platform
```

