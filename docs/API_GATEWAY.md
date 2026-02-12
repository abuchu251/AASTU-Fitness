# API Gateway Documentation

## Overview

The API Gateway provides a single entry point for all microservices, handling routing, authentication, rate limiting, and more.

## Architecture

```
Client → API Gateway → Microservices
         (NGINX)      (Auth, Workout, etc.)
```

## Features

1. **Unified API Endpoint**: Single URL for all services
2. **Request Routing**: Routes to appropriate microservice
3. **CORS Handling**: Cross-origin resource sharing
4. **Load Balancing**: Distributes traffic across service instances
5. **SSL Termination**: Handles HTTPS
6. **Rate Limiting**: (Can be added)
7. **Authentication**: (Can be added)

## Endpoints

### Base URL
- **Local**: http://localhost:8080
- **Kubernetes**: http://api-gateway.fitness-platform.svc.cluster.local

### Service Routes

| Service | Gateway Path | Backend Service |
|---------|--------------|-----------------|
| Auth | `/api/v1/auth` | `auth-service:8012` |
| Workout | `/api/v1/workouts` | `workout-ingest-service:8010` |
| Achievement | `/api/v1/achievements` | `achievement-engine:8011` |
| Leaderboard | `/api/v1/leaderboard` | `analytics-leaderboard-service:8020` |
| Notification | `/api/v1/notifications` | `notification-service:8030` |
| WebSocket | `/ws` | `notification-service:8030` |

## Usage Examples

### Authentication
```bash
# Register
curl http://api-gateway/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}'

# Login
curl http://api-gateway/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}'
```

### Workout Submission
```bash
curl http://api-gateway/api/v1/workouts/submit \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"activity_type":"running","duration_minutes":30}'
```

## Deployment

### Kubernetes

```bash
# Deploy API Gateway
kubectl apply -f k8s/api-gateway/nginx-gateway.yaml

# Verify
kubectl get pods -n fitness-platform -l app=api-gateway
kubectl get svc -n fitness-platform api-gateway
```

### Access

```bash
# Port forward
kubectl port-forward -n fitness-platform svc/api-gateway 8080:80

# Test
curl http://localhost:8080/health
```

## Configuration

### Update Routes

Edit `k8s/api-gateway/nginx-gateway.yaml` ConfigMap:

```yaml
data:
  nginx.conf: |
    # Add new routes here
    location /api/v1/new-service {
        proxy_pass http://new-service:8080;
    }
```

Apply changes:
```bash
kubectl apply -f k8s/api-gateway/nginx-gateway.yaml
kubectl rollout restart deployment/api-gateway -n fitness-platform
```

## Advanced Features

### Rate Limiting (Future)

Add to nginx.conf:
```nginx
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

server {
    limit_req zone=api_limit burst=20;
    # ...
}
```

### Authentication (Future)

Add JWT validation middleware or use service mesh.

### Monitoring

- Logs: `kubectl logs -n fitness-platform deployment/api-gateway`
- Metrics: (Can add Prometheus exporter)

## Alternatives

1. **Kong**: Feature-rich API gateway
2. **Traefik**: Cloud-native reverse proxy
3. **Istio Gateway**: Service mesh gateway
4. **Ambassador**: Kubernetes-native API gateway

## Resources

- [NGINX Documentation](https://nginx.org/en/docs/)
- [Kong Gateway](https://konghq.com/kong/)
- [Traefik](https://traefik.io/)

