# Kubernetes Deployment Guide

This directory contains Kubernetes manifests for deploying the Event-Driven Fitness Platform.

## Architecture Overview

### Components
- **5 PostgreSQL Databases** (StatefulSets) - One per microservice
- **1 RabbitMQ** (StatefulSet) - Message broker
- **1 Redis** (Deployment) - Optional, for backward compatibility
- **5 Backend Microservices** (Deployments) - Stateless services
- **1 Frontend** (Deployment) - React application
- **Ingress** - External access point

### Resource Organization
```
k8s/
├── namespace.yaml              # Namespace definition
├── configmaps/                 # Non-sensitive configuration
│   ├── app-config.yaml
│   └── frontend-config.yaml
├── secrets/                    # Sensitive data (passwords, keys)
│   └── app-secrets.yaml
├── databases/                  # PostgreSQL StatefulSets
│   ├── postgres-workout.yaml
│   ├── postgres-achievement.yaml
│   ├── postgres-leaderboard.yaml
│   ├── postgres-notification.yaml
│   └── postgres-auth.yaml
├── infrastructure/             # RabbitMQ, Redis
│   ├── rabbitmq.yaml
│   └── redis.yaml
├── services/                   # Backend microservices
│   ├── auth-service.yaml
│   ├── workout-ingest-service.yaml
│   ├── achievement-engine.yaml
│   ├── analytics-leaderboard-service.yaml
│   └── notification-service.yaml
├── frontend/                   # Frontend application
│   └── frontend.yaml
├── ingress/                    # External access
│   └── ingress.yaml
└── README.md                   # This file
```

## Prerequisites

1. **Kubernetes Cluster** (minikube, kind, or cloud provider)
2. **kubectl** configured to access your cluster
3. **Docker images** built and pushed to a registry (or use local images with minikube)

## Deployment Steps

### 1. Create Namespace
```bash
kubectl apply -f k8s/namespace.yaml
```

### 2. Create Secrets
```bash
# Edit secrets/app-secrets.yaml with your actual values
kubectl apply -f k8s/secrets/app-secrets.yaml
```

### 3. Create ConfigMaps
```bash
kubectl apply -f k8s/configmaps/
```

### 4. Deploy Infrastructure (Databases & Message Broker)
```bash
# Deploy databases
kubectl apply -f k8s/databases/

# Deploy RabbitMQ
kubectl apply -f k8s/infrastructure/rabbitmq.yaml

# Optional: Deploy Redis
kubectl apply -f k8s/infrastructure/redis.yaml
```

### 5. Deploy Backend Services
```bash
kubectl apply -f k8s/services/
```

### 6. Deploy Frontend
```bash
kubectl apply -f k8s/frontend/
```

### 7. Deploy Ingress
```bash
kubectl apply -f k8s/ingress/
```

## Quick Deploy (All at Once)
```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/secrets/
kubectl apply -f k8s/configmaps/
kubectl apply -f k8s/databases/
kubectl apply -f k8s/infrastructure/
kubectl apply -f k8s/services/
kubectl apply -f k8s/frontend/
kubectl apply -f k8s/ingress/
```

## Accessing Services

### Port Forwarding (Development)
```bash
# Frontend
kubectl port-forward -n fitness-platform svc/frontend 3000:80

# Auth Service
kubectl port-forward -n fitness-platform svc/auth-service 8012:8012

# Workout Service
kubectl port-forward -n fitness-platform svc/workout-ingest-service 8010:8010
```

### Using Ingress
If Ingress is configured, access services via:
- Frontend: http://fitness-platform.local (or your configured domain)
- API: http://fitness-platform.local/api

## Scaling Services

Scale any service horizontally:
```bash
kubectl scale deployment auth-service -n fitness-platform --replicas=3
kubectl scale deployment workout-ingest-service -n fitness-platform --replicas=2
```

## Monitoring

### Check Pod Status
```bash
kubectl get pods -n fitness-platform
```

### Check Service Status
```bash
kubectl get svc -n fitness-platform
```

### View Logs
```bash
kubectl logs -n fitness-platform deployment/auth-service
kubectl logs -n fitness-platform deployment/workout-ingest-service -f
```

### Describe Resources
```bash
kubectl describe pod <pod-name> -n fitness-platform
kubectl describe deployment auth-service -n fitness-platform
```

## Troubleshooting

### Pods Not Starting
```bash
# Check pod events
kubectl describe pod <pod-name> -n fitness-platform

# Check logs
kubectl logs <pod-name> -n fitness-platform
```

### Database Connection Issues
```bash
# Verify database pods are running
kubectl get pods -n fitness-platform | grep postgres

# Check database logs
kubectl logs -n fitness-platform statefulset/postgres-workout
```

### RabbitMQ Connection Issues
```bash
# Check RabbitMQ pod
kubectl get pods -n fitness-platform | grep rabbitmq

# Port forward to access management UI
kubectl port-forward -n fitness-platform svc/rabbitmq 15672:15672
# Then access http://localhost:15672
```

## Cleanup

To remove all resources:
```bash
kubectl delete namespace fitness-platform
```

Or delete resources individually:
```bash
kubectl delete -f k8s/ingress/
kubectl delete -f k8s/frontend/
kubectl delete -f k8s/services/
kubectl delete -f k8s/infrastructure/
kubectl delete -f k8s/databases/
kubectl delete -f k8s/configmaps/
kubectl delete -f k8s/secrets/
kubectl delete -f k8s/namespace.yaml
```

## Production Considerations

1. **Use Production-Grade Secrets Management**
   - Consider using external secret managers (AWS Secrets Manager, HashiCorp Vault)
   - Use Sealed Secrets or External Secrets Operator

2. **Resource Limits**
   - Set appropriate CPU and memory limits for all pods
   - Use ResourceQuotas for namespace limits

3. **High Availability**
   - Deploy multiple replicas of stateless services
   - Use PodDisruptionBudgets for graceful shutdowns
   - Consider database replication for PostgreSQL

4. **Monitoring & Logging**
   - Deploy Prometheus for metrics
   - Use ELK stack or Loki for centralized logging
   - Set up alerts for critical services

5. **Backup & Recovery**
   - Regular backups of PostgreSQL databases
   - Backup RabbitMQ data
   - Test disaster recovery procedures

6. **Security**
   - Use NetworkPolicies to restrict pod-to-pod communication
   - Enable RBAC with least privilege
   - Use TLS for all external communications
   - Regularly update base images

7. **CI/CD**
   - Automate deployments with GitOps (ArgoCD, Flux)
   - Use Helm charts for easier management
   - Implement blue-green or canary deployments

