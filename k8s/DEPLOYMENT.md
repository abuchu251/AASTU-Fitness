# Kubernetes Deployment Guide

## Quick Start

### Prerequisites
1. Kubernetes cluster (minikube, kind, or cloud provider)
2. kubectl configured
3. Docker images built and available (or use local registry with minikube)

### Step 1: Build and Push Images

If using minikube with local images:
```bash
# Set Docker to use minikube's Docker daemon
eval $(minikube docker-env)

# Build images
docker-compose build
```

If using a container registry:
```bash
# Tag and push images
docker tag event_driven_fitness_platform_new-auth-service:latest your-registry/auth-service:latest
docker push your-registry/auth-service:latest
# Repeat for all services...
```

### Step 2: Update Image References

Edit the deployment files in `k8s/services/` and `k8s/frontend/` to use your image registry:
```yaml
image: your-registry/auth-service:latest
```

### Step 3: Deploy

**Option A: Using Kustomize (Recommended)**
```bash
kubectl apply -k k8s/
```

**Option B: Manual Deployment**
```bash
# 1. Create namespace
kubectl apply -f k8s/namespace.yaml

# 2. Create secrets (edit first!)
kubectl apply -f k8s/secrets/app-secrets.yaml

# 3. Create configmaps
kubectl apply -f k8s/configmaps/

# 4. Deploy databases
kubectl apply -f k8s/databases/

# 5. Deploy infrastructure
kubectl apply -f k8s/infrastructure/

# 6. Deploy services
kubectl apply -f k8s/services/

# 7. Deploy frontend
kubectl apply -f k8s/frontend/

# 8. Deploy ingress
kubectl apply -f k8s/ingress/
```

### Step 4: Verify Deployment

```bash
# Check all pods
kubectl get pods -n fitness-platform

# Check services
kubectl get svc -n fitness-platform

# Check ingress
kubectl get ingress -n fitness-platform
```

### Step 5: Access Services

**Using Port Forwarding:**
```bash
# Frontend
kubectl port-forward -n fitness-platform svc/frontend 3000:80

# RabbitMQ Management UI
kubectl port-forward -n fitness-platform svc/rabbitmq-management 15672:15672
```

**Using Ingress:**
- Update `/etc/hosts` (or DNS) to point `fitness-platform.local` to your ingress IP
- Access: http://fitness-platform.local

## Production Considerations

### 1. Update Secrets
**CRITICAL:** Change all default passwords in `k8s/secrets/app-secrets.yaml`:
- PostgreSQL password
- RabbitMQ credentials
- JWT secret key

### 2. Use Production Secret Management
- External Secrets Operator
- Sealed Secrets
- Cloud provider secret managers

### 3. Resource Limits
Adjust resource requests/limits based on your cluster capacity and workload.

### 4. High Availability
- Increase replicas for stateless services
- Consider database replication
- Use PodDisruptionBudgets

### 5. Monitoring
- Deploy Prometheus for metrics
- Set up centralized logging
- Configure alerts

### 6. Backup Strategy
- Regular PostgreSQL backups
- RabbitMQ data backups
- Test disaster recovery

## Troubleshooting

### Pods Not Starting
```bash
# Describe pod
kubectl describe pod <pod-name> -n fitness-platform

# Check logs
kubectl logs <pod-name> -n fitness-platform

# Check events
kubectl get events -n fitness-platform --sort-by='.lastTimestamp'
```

### Database Connection Issues
```bash
# Verify database pods
kubectl get pods -n fitness-platform | grep postgres

# Test connection from a pod
kubectl run -it --rm debug --image=postgres:15-alpine --restart=Never -n fitness-platform -- psql -h postgres-auth -U postgres -d authdb
```

### RabbitMQ Issues
```bash
# Check RabbitMQ pod
kubectl logs -n fitness-platform statefulset/rabbitmq

# Access management UI
kubectl port-forward -n fitness-platform svc/rabbitmq-management 15672:15672
```

## Scaling

Scale any service:
```bash
kubectl scale deployment auth-service -n fitness-platform --replicas=3
```

## Cleanup

Remove everything:
```bash
kubectl delete namespace fitness-platform
```

