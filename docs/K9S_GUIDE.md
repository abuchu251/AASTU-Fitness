# Kubernetes K-9s Guide

## What is K-9s?

K-9s is a terminal UI for managing Kubernetes clusters. It provides a curses-based interface that makes it easier to navigate and manage Kubernetes resources compared to using `kubectl` commands.

---

## Installation

### Windows

#### Option 1: Using Chocolatey
```powershell
choco install k9s
```

#### Option 2: Using Scoop
```powershell
scoop install k9s
```

#### Option 3: Manual Download
1. Download from: https://github.com/derailed/k9s/releases
2. Extract `k9s.exe` to a directory in your PATH
3. Or download directly:
   ```powershell
   # Download latest release
   Invoke-WebRequest -Uri "https://github.com/derailed/k9s/releases/latest/download/k9s_Windows_x86_64.zip" -OutFile "k9s.zip"
   Expand-Archive k9s.zip
   # Add k9s.exe to PATH
   ```

### macOS
```bash
brew install k9s
```

### Linux
```bash
# Download binary
wget https://github.com/derailed/k9s/releases/latest/download/k9s_Linux_x86_64.tar.gz
tar -xzf k9s_Linux_x86_64.tar.gz
sudo mv k9s /usr/local/bin/
```

---

## Quick Start

### Launch K-9s

```bash
# Basic launch
k9s

# Specify namespace
k9s -n fitness-platform

# Specify context
k9s --context docker-desktop
```

### First Launch

On first launch, K-9s will:
1. Scan your Kubernetes cluster
2. Show all resources
3. Display pods view by default

---

## Navigation

### Views

Press the key to switch views:

| Key | View | Description |
|-----|------|-------------|
| `0` | All Namespaces | View all namespaces |
| `:` | Command Mode | Enter commands |
| `?` | Help | Show keyboard shortcuts |
| `q` | Quit | Exit K-9s |
| `Ctrl+C` | Quit | Exit K-9s |

### Resource Views

| Key | Resource | Description |
|-----|----------|-------------|
| `:pods` or `po` | Pods | View pods |
| `:deployments` or `deploy` | Deployments | View deployments |
| `:services` or `svc` | Services | View services |
| `:statefulsets` or `sts` | StatefulSets | View statefulsets |
| `:configmaps` or `cm` | ConfigMaps | View configmaps |
| `:secrets` | Secrets | View secrets |
| `:pvc` | PersistentVolumeClaims | View PVCs |
| `:ingress` or `ing` | Ingress | View ingress |
| `:nodes` or `no` | Nodes | View nodes |
| `:namespaces` or `ns` | Namespaces | View namespaces |

### Navigation Keys

| Key | Action |
|-----|--------|
| `↑` `↓` | Navigate up/down |
| `Enter` | View details |
| `Esc` | Go back |
| `/` | Filter/search |
| `d` | Describe resource |
| `e` | Edit resource |
| `l` | View logs |
| `s` | Shell into pod |
| `x` | Delete resource |
| `Ctrl+A` | Select all |
| `Space` | Select/deselect |

---

## Common Operations

### View Pods

1. Launch K-9s: `k9s -n fitness-platform`
2. Press `po` or type `:pods`
3. Navigate with arrow keys
4. Press `Enter` to view pod details
5. Press `l` to view logs
6. Press `s` to shell into pod

### View Logs

1. Select a pod
2. Press `l` to view logs
3. Press `f` to follow logs (like `tail -f`)
4. Press `Esc` to go back

### Shell into Pod

1. Select a pod
2. Press `s` to shell into pod
3. Type commands
4. Type `exit` to return

### Describe Resource

1. Select resource
2. Press `d` to describe
3. View detailed information
4. Press `Esc` to go back

### Delete Resource

1. Select resource
2. Press `x` to delete
3. Confirm deletion
4. **Warning**: This deletes the resource!

### Edit Resource

1. Select resource
2. Press `e` to edit
3. Edit YAML in editor
4. Save and exit
5. Changes applied immediately

### Filter/Search

1. Press `/` to enter filter mode
2. Type search term
3. Press `Enter` to filter
4. Press `Esc` to clear filter

---

## Fitness Platform Specific

### View All Resources

```bash
# Launch K-9s in fitness-platform namespace
k9s -n fitness-platform
```

### Common Views for Our Platform

1. **Pods**: `po` - See all running pods
2. **Deployments**: `deploy` - See deployments
3. **StatefulSets**: `sts` - See databases and RabbitMQ
4. **Services**: `svc` - See service endpoints
5. **ConfigMaps**: `cm` - See configuration
6. **Secrets**: `secrets` - See secrets (values hidden)

### Monitor Service Health

1. View pods: `po`
2. Check status column (Running, Pending, Error)
3. Select pod and press `d` to describe
4. Check events section for issues

### View Service Logs

1. Go to pods view: `po`
2. Select pod (e.g., `workout-ingest-service-xxx`)
3. Press `l` for logs
4. Press `f` to follow logs

### Check Circuit Breaker State

1. View logs: Select pod → `l`
2. Filter: Press `/` and type "circuit breaker"
3. Look for state transitions

### Monitor RabbitMQ

1. View StatefulSet: `sts`
2. Select `rabbitmq-0`
3. Press `l` for logs
4. Or shell in: `s` and run `rabbitmqctl status`

---

## Keyboard Shortcuts Reference

### Navigation
- `↑` `↓` - Move up/down
- `Enter` - View details
- `Esc` - Go back
- `q` - Quit

### Actions
- `d` - Describe
- `e` - Edit
- `l` - Logs
- `s` - Shell
- `x` - Delete
- `y` - YAML view

### Filtering
- `/` - Filter
- `Ctrl+F` - Find
- `Esc` - Clear filter

### Selection
- `Space` - Select
- `Ctrl+A` - Select all
- `a` - Show all resources

---

## Configuration

### K-9s Config File

Location: `~/.k9s/config.yml`

```yaml
k9s:
  liveViewAutoRefresh: true
  refreshRate: 2
  maxConnRetry: 5
  readOnly: false
  noExitOnCtrlC: false
  ui:
    enableMouse: true
    headless: false
    logoless: false
    crumbsless: false
    reactive: false
    noIcons: false
  skipLatestRevCheck: false
  disablePodCounting: false
  shellPod:
    image: busybox:1.35.0
    namespace: default
    limits:
      cpu: 100m
      memory: 100Mi
```

### Customize Views

Edit `~/.k9s/views.yml` to customize resource views.

---

## Tips & Tricks

### 1. Quick Pod Restart
- Select pod → `x` → Confirm
- Kubernetes will recreate it

### 2. Watch Multiple Resources
- Use `Ctrl+A` to select multiple
- View logs of all selected

### 3. Quick Filter
- Press `/` and type resource name
- Quickly find specific resources

### 4. View Events
- Go to pods view
- Select pod → `d` → Scroll to Events section

### 5. Compare Resources
- Select resource → `y` to view YAML
- Compare with expected configuration

---

## Troubleshooting

### K-9s Won't Start

1. **Check kubectl access**
   ```bash
   kubectl cluster-info
   ```

2. **Check kubeconfig**
   ```bash
   kubectl config view
   ```

3. **Check permissions**
   ```bash
   kubectl auth can-i get pods
   ```

### Can't See Resources

1. **Check namespace**
   ```bash
   k9s -n fitness-platform
   ```

2. **Check context**
   ```bash
   kubectl config current-context
   k9s --context docker-desktop
   ```

### Slow Performance

1. **Reduce refresh rate**
   - Edit `~/.k9s/config.yml`
   - Increase `refreshRate`

2. **Disable auto-refresh**
   - Set `liveViewAutoRefresh: false`

---

## Comparison: kubectl vs K-9s

### kubectl
```bash
# View pods
kubectl get pods -n fitness-platform

# View logs
kubectl logs -f deployment/workout-ingest-service -n fitness-platform

# Describe pod
kubectl describe pod <pod-name> -n fitness-platform

# Shell into pod
kubectl exec -it <pod-name> -n fitness-platform -- /bin/sh
```

### K-9s
- Navigate visually
- No need to remember exact resource names
- Quick access to logs, shell, describe
- Real-time updates
- Better for exploration

**Use kubectl for**: Scripts, automation, CI/CD
**Use K-9s for**: Interactive management, debugging, exploration

---

## Best Practices

1. **Always specify namespace**
   ```bash
   k9s -n fitness-platform
   ```

2. **Use filters** to find resources quickly

3. **Check logs regularly** to monitor health

4. **Don't delete resources** unless you're sure (use `x` carefully)

5. **Use describe** (`d`) to understand resource state

6. **Monitor events** for troubleshooting

---

## Resources

- **K-9s GitHub**: https://github.com/derailed/k9s
- **K-9s Documentation**: https://k9scli.io/
- **Keyboard Shortcuts**: Press `?` in K-9s

---

## Quick Reference Card

```
Launch:           k9s -n fitness-platform
Pods:             po
Deployments:      deploy
Services:         svc
StatefulSets:     sts
Logs:             l (on selected pod)
Shell:            s (on selected pod)
Describe:         d (on selected resource)
Delete:           x (on selected resource)
Filter:           /
Quit:             q or Ctrl+C
Help:             ?
```

---

**Happy K-9s-ing! 🐶**

