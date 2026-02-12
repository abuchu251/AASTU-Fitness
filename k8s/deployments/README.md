# Deployment Strategies

## Blue-Green Deployment

### Overview
Blue-green deployment maintains two identical production environments. Only one is live at a time.

### How It Works
1. **Blue** environment is currently live
2. Deploy new version to **Green** environment
3. Test green environment
4. Switch traffic from blue to green
5. Keep blue as rollback option

### Usage

```bash
# Deploy to green
kubectl apply -f k8s/deployments/blue-green-deployment.yaml

# Switch traffic (update service selector)
kubectl patch service workout-ingest-service -n fitness-platform \
  -p '{"spec":{"selector":{"version":"green"}}}'

# Rollback (switch back to blue)
kubectl patch service workout-ingest-service -n fitness-platform \
  -p '{"spec":{"selector":{"version":"blue"}}}'
```

### Benefits
- Zero downtime
- Instant rollback
- Easy testing

### Drawbacks
- Requires double resources
- Database migration complexity

---

## Canary Deployment

### Overview
Canary deployment gradually rolls out changes to a small subset of users.

### How It Works
1. Deploy new version alongside current version
2. Route small percentage of traffic to new version
3. Monitor metrics and errors
4. Gradually increase traffic if successful
5. Complete rollout or rollback

### Usage

```bash
# Deploy canary
kubectl apply -f k8s/deployments/canary-deployment.yaml

# Adjust traffic split (if using Istio)
kubectl apply -f k8s/deployments/canary-traffic-split.yaml

# Promote canary (100% traffic)
kubectl scale deployment workout-ingest-service-canary --replicas=10 -n fitness-platform
kubectl scale deployment workout-ingest-service-stable --replicas=0 -n fitness-platform
```

### Benefits
- Low risk
- Gradual rollout
- Easy rollback

### Drawbacks
- Requires traffic splitting (Istio/Linkerd)
- More complex setup

---

## Rolling Update (Default)

### Overview
Kubernetes default deployment strategy. Gradually replaces old pods with new ones.

### Usage

```bash
# Update image
kubectl set image deployment/workout-ingest-service \
  workout-ingest-service=workout-ingest-service:v2.0.0 \
  -n fitness-platform

# Monitor rollout
kubectl rollout status deployment/workout-ingest-service -n fitness-platform

# Rollback if needed
kubectl rollout undo deployment/workout-ingest-service -n fitness-platform
```

### Benefits
- Simple
- Built into Kubernetes
- No extra resources

### Drawbacks
- Brief service interruption possible
- Slower rollback

---

## Choosing a Strategy

| Strategy | Use When | Complexity |
|----------|----------|------------|
| **Rolling Update** | Small changes, low risk | Low |
| **Blue-Green** | Major releases, zero downtime required | Medium |
| **Canary** | High-risk changes, need gradual rollout | High |

---

## Best Practices

1. **Test in staging first**
2. **Monitor metrics** during deployment
3. **Have rollback plan** ready
4. **Use health checks** to verify deployment
5. **Document deployment process**

---

## Resources

- [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- [Istio Traffic Management](https://istio.io/latest/docs/tasks/traffic-management/)

