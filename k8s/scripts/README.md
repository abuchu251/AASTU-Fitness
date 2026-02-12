# Kubernetes Deployment Scripts

Helper scripts for deploying and managing the Fitness Platform on Kubernetes.

## Scripts

### `deploy.sh`
Deploys the entire platform to Kubernetes.

```bash
./deploy.sh [namespace]
```

**Features:**
- Creates namespace
- Deploys secrets, configmaps
- Deploys databases and infrastructure
- Deploys backend services
- Deploys frontend
- Waits for services to be ready
- Shows deployment summary

### `undeploy.sh`
Removes all resources from Kubernetes.

```bash
./undeploy.sh [namespace]
```

**Warning:** This deletes ALL resources in the namespace!

### `check-status.sh`
Shows current status of all resources.

```bash
./check-status.sh [namespace]
```

**Shows:**
- Pod status
- Services
- Persistent volumes
- Ingress
- Resource usage
- Recent events

### `build-and-push-images.sh`
Builds and pushes all Docker images.

```bash
./build-and-push-images.sh [registry] [tag]
```

**Examples:**
```bash
# Local registry
./build-and-push-images.sh localhost:5000 latest

# Docker Hub
./build-and-push-images.sh yourusername latest

# Private registry
./build-and-push-images.sh registry.example.com v1.0.0
```

### `build-frontend.sh`
Builds frontend with Kubernetes service URLs.

```bash
./build-frontend.sh [registry] [tag] [ingress-host]
```

**Examples:**
```bash
# With ingress
./build-frontend.sh localhost:5000 latest fitness-platform.local

# With service names (for development)
./build-frontend.sh localhost:5000 latest
```

### `update-image-references.sh`
Updates image references in all Kubernetes manifests.

```bash
./update-image-references.sh [registry] [tag]
```

**Example:**
```bash
./update-image-references.sh your-registry.io v1.0.0
```

### `port-forward-all.sh`
Sets up port forwarding for all services.

```bash
./port-forward-all.sh [namespace]
```

**Forwards:**
- Frontend: 3000
- Auth Service: 8012
- Workout Service: 8010
- Achievement Service: 8011
- Leaderboard Service: 8020
- Notification Service: 8030
- RabbitMQ Management: 15672

### `view-logs.sh`
Views logs for a specific service.

```bash
./view-logs.sh [service-name] [namespace]
```

**Examples:**
```bash
./view-logs.sh auth-service
./view-logs.sh workout-ingest-service
```

## Usage Examples

### Complete Deployment

```bash
# 1. Build images
./build-and-push-images.sh localhost:5000 latest

# 2. Update image references
./update-image-references.sh localhost:5000 latest

# 3. Build frontend with correct URLs
./build-frontend.sh localhost:5000 latest fitness-platform.local

# 4. Deploy
./deploy.sh

# 5. Check status
./check-status.sh

# 6. Port forward for testing
./port-forward-all.sh
```

### Development Workflow

```bash
# After making code changes
./build-and-push-images.sh localhost:5000 latest
./update-image-references.sh localhost:5000 latest

# Restart deployment
kubectl rollout restart deployment/auth-service -n fitness-platform

# View logs
./view-logs.sh auth-service
```

## Permissions

Make scripts executable:
```bash
chmod +x k8s/scripts/*.sh
```

## Requirements

- `kubectl` configured
- `docker` for building images
- `bash` shell
- Kubernetes cluster accessible

## Troubleshooting

### Scripts Not Executable
```bash
chmod +x k8s/scripts/*.sh
```

### kubectl Not Found
```bash
# Install kubectl
# macOS: brew install kubectl
# Linux: See https://kubernetes.io/docs/tasks/tools/
```

### Docker Not Found
```bash
# Install Docker Desktop or Docker Engine
```

