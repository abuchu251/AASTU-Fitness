# Kubernetes Quick Start Guide

## Prerequisites

1. **Kubernetes Cluster**
   - minikube: `minikube start`
   - kind: `kind create cluster`
   - Cloud provider (GKE, EKS, AKS)

2. **kubectl** configured to access your cluster

3. **Docker** for building images

## Quick Deployment (5 Steps)

### Step 1: Build Images

**Option A: Using Local Registry (minikube)**
```bash
# Set Docker to use minikube's Docker daemon
eval $(minikube docker-env)

# Build all images
cd k8s/scripts
chmod +x *.sh
./build-and-push-images.sh
```

**Option B: Using Container Registry**
```bash
# Build and push to your registry
./build-and-push-images.sh your-registry.io latest
```

### Step 2: Update Image References

```bash
cd k8s/scripts
./update-image-references.sh your-registry.io latest
```

Or manually edit the deployment files in `k8s/services/` and `k8s/frontend/`.

### Step 3: Update Secrets

**IMPORTANT:** Edit `k8s/secrets/app-secrets.yaml` and change:
- PostgreSQL password
- RabbitMQ credentials  
- JWT secret key

```bash
# Edit secrets
nano k8s/secrets/app-secrets.yaml
```

### Step 4: Deploy

```bash
cd k8s/scripts
chmod +x deploy.sh
./deploy.sh
```

Or manually:
```bash
kubectl apply -k k8s/
```

### Step 5: Access Services

**Option A: Port Forwarding**
```bash
cd k8s/scripts
./port-forward-all.sh
```

Then access:
- Frontend: http://localhost:3000
- RabbitMQ UI: http://localhost:15672 (admin/admin)

**Option B: Using Ingress**
```bash
# Get ingress IP
kubectl get ingress -n fitness-platform

# Add to /etc/hosts (or DNS)
# <ingress-ip> fitness-platform.local

# Access
# http://fitness-platform.local
```

## Verify Deployment

```bash
# Check status
cd k8s/scripts
./check-status.sh

# Or manually
kubectl get pods -n fitness-platform
kubectl get svc -n fitness-platform
```

## View Logs

```bash
cd k8s/scripts
./view-logs.sh auth-service
./view-logs.sh workout-ingest-service
```

## Troubleshooting

### Pods Not Starting
```bash
# Describe pod
kubectl describe pod <pod-name> -n fitness-platform

# Check events
kubectl get events -n fitness-platform --sort-by='.lastTimestamp'
```

### Database Connection Issues
```bash
# Check database pods
kubectl get pods -n fitness-platform | grep postgres

# Test connection
kubectl run -it --rm debug --image=postgres:15-alpine --restart=Never -n fitness-platform -- psql -h postgres-auth -U postgres -d authdb
```

### Image Pull Errors
```bash
# For minikube, make sure you're using minikube's Docker
eval $(minikube docker-env)

# Rebuild images
./build-and-push-images.sh
```

## Cleanup

```bash
cd k8s/scripts
./undeploy.sh
```

## Next Steps

1. **Set up monitoring** (Prometheus, Grafana)
2. **Configure backups** for databases
3. **Set up CI/CD** pipeline
4. **Add NetworkPolicies** for security
5. **Configure auto-scaling** (HPA)

