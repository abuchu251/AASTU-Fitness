# Monitoring Setup Guide

## Overview

This guide explains how to set up monitoring for the fitness platform using Prometheus and Grafana.

## Prerequisites

- Kubernetes cluster running
- `kubectl` configured
- Helm installed (optional, for easier setup)

---

## Prometheus Setup

### Option 1: Using Prometheus Operator (Recommended)

```bash
# Add Prometheus Operator Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus Operator
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace
```

### Option 2: Manual Setup

See `k8s/monitoring/prometheus.yaml` for manual configuration.

### Access Prometheus

```bash
# Port forward
kubectl port-forward -n monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090

# Open browser: http://localhost:9090
```

---

## Grafana Setup

### Using Helm (with Prometheus Operator)

Grafana is included with the Prometheus Operator stack.

### Access Grafana

```bash
# Get admin password
kubectl get secret -n monitoring prometheus-grafana -o jsonpath="{.data.admin-password}" | base64 -d

# Port forward
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# Open browser: http://localhost:3000
# Username: admin
# Password: (from above)
```

---

## Service Metrics

### Enable Metrics in Services

Services need to expose metrics endpoints. FastAPI can use `prometheus-fastapi-instrumentator`:

```python
# In main.py
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(...)
Instrumentator().instrument(app).expose(app)
```

### Metrics Exposed

- HTTP request count
- HTTP request duration
- HTTP error count
- Database connection pool size
- Circuit breaker state
- Rate limit hits

---

## RabbitMQ Metrics

### RabbitMQ Prometheus Plugin

RabbitMQ has built-in Prometheus support:

```bash
# Enable plugin
docker exec rabbitmq-broker rabbitmq-plugins enable rabbitmq_prometheus

# Access metrics
curl http://localhost:15692/metrics
```

### Kubernetes ServiceMonitor

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: rabbitmq
spec:
  selector:
    matchLabels:
      app: rabbitmq
  endpoints:
  - port: metrics
    path: /metrics
```

---

## Grafana Dashboards

### Import Dashboards

1. Go to Grafana → Dashboards → Import
2. Use dashboard IDs:
   - Kubernetes: 315
   - Prometheus: 3662
   - RabbitMQ: 10991

### Custom Dashboard

Create custom dashboard for fitness platform:
- Service health
- Request rates
- Error rates
- Circuit breaker states
- Database performance
- RabbitMQ queue depths

---

## Alerting

### AlertManager

AlertManager is included with Prometheus Operator.

### Alert Rules

Create alert rules in `k8s/monitoring/alerts.yaml`:

```yaml
groups:
- name: fitness-platform
  rules:
  - alert: CircuitBreakerOpen
    expr: circuit_breaker_state{state="open"} == 1
    for: 5m
    annotations:
      summary: "Circuit breaker is open"
  
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
    for: 5m
    annotations:
      summary: "High error rate detected"
```

---

## Logging Aggregation

### Option 1: Loki (Recommended)

```bash
# Install Loki
helm repo add grafana https://grafana.github.io/helm-charts
helm install loki grafana/loki-stack -n monitoring
```

### Option 2: ELK Stack

```bash
# Install ELK
helm repo add elastic https://helm.elastic.co
helm install elasticsearch elastic/elasticsearch
helm install kibana elastic/kibana
helm install logstash elastic/logstash
```

---

## Distributed Tracing

### Option 1: Jaeger

```bash
# Install Jaeger Operator
kubectl create namespace observability
kubectl create -f https://github.com/jaegertracing/jaeger-operator/releases/download/v1.47.0/jaeger-operator.yaml -n observability
```

### Option 2: Zipkin

```bash
# Install Zipkin
kubectl apply -f https://raw.githubusercontent.com/openzipkin/zipkin/master/zipkin-kubernetes/zipkin.yaml
```

---

## Quick Start

### Minimal Setup

```bash
# 1. Install Prometheus Operator
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace

# 2. Port forward Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# 3. Access Grafana
# http://localhost:3000
# Username: admin
# Password: prom-operator
```

---

## Resources

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator)

