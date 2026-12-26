# Kubernetes Cluster Monitoring & Observability

A clean, beginner-friendly DevOps project that deploys a containerized Python Flask application on a **Kubernetes cluster** and monitors real-time **CPU, memory, traffic, latency, and application health** using **Prometheus** and **Grafana**.

---

## Resume Highlights

- **Kubernetes Cluster Monitoring & Observability** | Deployed a containerized application on a Kubernetes cluster with health probes, resource limits, and Prometheus scrape annotations.
- Configured **Prometheus** (with RBAC, Kubernetes service discovery, `kube-state-metrics`, and `node-exporter`) and **Grafana** for real-time monitoring.
- Created pre-provisioned **Grafana dashboards** and Prometheus **alert rules** to monitor CPU, memory, request latency, error rates, and pod/application health.

---

## Architecture

```mermaid
flowchart LR
    User["User / Traffic"] --> App["Flask Demo App (2 Replicas)<br/>/health · /ready · /metrics"]
    KSM["kube-state-metrics<br/>(Pod & Restart Metrics)"]
    NE["node-exporter DaemonSet<br/>(Node CPU & Memory)"]
    CAD["kubelet cAdvisor<br/>(Container Metrics)"]

    Prom["Prometheus<br/>(Scrape + Alert Rules)"]
    Graf["Grafana<br/>(Pre-Built Dashboards)"]

    Prom -- "scrape /metrics" --> App
    Prom -- "scrape :8080" --> KSM
    Prom -- "scrape :9100" --> NE
    Prom -- "API proxy" --> CAD
    Graf -- "PromQL queries" --> Prom
```

---

## What's Included

| Component | Purpose | Access Port |
| --- | --- | --- |
| **Flask Demo App** (`demo-app` namespace) | Containerized web service with `/health`, `/ready`, `/api/load`, `/api/error`, and Prometheus `/metrics` | NodePort `30080` / local `5000` |
| **Prometheus** (`monitoring` namespace) | Auto-discovers pods via annotations, collects cluster/app metrics, and evaluates alert rules | NodePort `30090` / local `9090` |
| **Grafana** (`monitoring` namespace) | Auto-provisioned datasource and **Kubernetes Cluster & App Monitoring** dashboard | NodePort `30030` / local `3000` |
| **kube-state-metrics** | Exposes Kubernetes pod phase, deployment, and container restart metrics | Internal `:8080` |
| **node-exporter** | DaemonSet exposing node-level CPU and memory utilization | Internal `:9100` |

---

## Grafana Dashboard Panels

The pre-provisioned dashboard (`monitoring/grafana/dashboards/k8s-app-monitoring.json`) loads automatically as the Grafana home page and tracks:

1. **Application Health & Overview**
   - Application Health (`HEALTHY` / `DOWN`)
   - App Instances Up
   - HTTP 5xx Error Rate (%)
   - Max App Uptime
2. **Application CPU, Memory & Traffic**
   - Request Rate by Endpoint (`req/s`)
   - HTTP Request Latency (`p50` & `p95`)
   - App Process CPU Usage (%)
   - App Process Memory Usage (RSS)
3. **Kubernetes Cluster Health** *(when deployed on Kubernetes)*
   - Running Pods
   - Container Restarts (1h)
   - Node CPU Usage (%)
   - Node Memory Usage (%)

---

## Quick Start (Kubernetes — Minikube)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (running)
- [Minikube](https://minikube.sigs.k8s.io/docs/start/)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)

### 1. Start Minikube
```bash
minikube start --cpus=2 --memory=4096
```

### 2. Deploy Everything
On **Windows (PowerShell)**:
```powershell
.\scripts\deploy.ps1
```

On **Linux / macOS / Git Bash**:
```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

Or manually:
```bash
minikube image build -t k8s-monitored-app:1.0.0 ./app
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/app/
kubectl apply -f k8s/kube-state-metrics/
kubectl apply -f k8s/node-exporter/
kubectl apply -f k8s/prometheus/
kubectl apply -f k8s/grafana/
```

### 3. Access the UIs (Port-Forwarding)
Run each command in a separate terminal:
```bash
kubectl port-forward -n demo-app svc/demo-app 5000:80
kubectl port-forward -n monitoring svc/prometheus 9090:9090
kubectl port-forward -n monitoring svc/grafana 3000:3000
```

- **Demo App:** http://localhost:5000 (click buttons to generate normal traffic, CPU spikes, or 500 errors)
- **Prometheus:** http://localhost:9090 (check **Status → Targets** and **Alerts**)
- **Grafana:** http://localhost:3000 (default demo login: `admin` / `admin`)

> **Security note:** The default `admin / admin` Grafana credentials are strictly for local demo purposes. Use a Kubernetes `Secret` before deploying to any shared or production cluster.

---

## Alternative: Quick Local Run (Docker Compose)

If you want to preview the app, Prometheus, and Grafana without starting a Kubernetes cluster:

```bash
docker compose up --build
```

- App: http://localhost:5000
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (`admin` / `admin`)

*(Note: Row 3 "Kubernetes Cluster Health" panels require the Kubernetes stack with `kube-state-metrics` and `node-exporter`.)*

---

## Alerting Rules

Configured in `k8s/prometheus/rules.yaml`:

| Alert | Trigger Condition | Severity |
| --- | --- | --- |
| `DemoAppDown` | `up{job="demo-app"} == 0` for `1m` | `critical` |
| `HighErrorRate` | HTTP 5xx error rate > `5%` for `2m` | `warning` |
| `HighNodeCPUUsage` | Node CPU usage > `85%` for `5m` | `warning` |
| `HighNodeMemoryUsage` | Node memory usage > `85%` for `5m` | `warning` |

---

## Useful PromQL Queries

```promql
# Request rate per second by endpoint
sum by (endpoint) (rate(http_requests_total[1m]))

# p95 HTTP latency in seconds
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))

# Application process CPU usage (%)
rate(process_cpu_seconds_total{job="demo-app"}[1m]) * 100

# Application resident memory (bytes)
process_resident_memory_bytes{job="demo-app"}

# Node CPU usage (%)
100 - (avg by (node) (rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100)
```

---

## Running Tests Locally

```bash
cd app
pip install -r requirements.txt -r requirements-dev.txt
pytest -v
```

---

## Cleanup

**Kubernetes (PowerShell):**
```powershell
.\scripts\cleanup.ps1
```

**Kubernetes (kubectl):**
```bash
kubectl delete namespace demo-app monitoring
```

**Docker Compose:**
```bash
docker compose down -v
```

---

## Repository Structure

```text
├── .github/workflows/ci.yml             # Unit tests, YAML/JSON validation, Docker build check
├── app/
│   ├── app.py                           # Flask app with Prometheus instrumentation
│   ├── Dockerfile                       # Non-root production container image
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── templates/index.html             # Interactive status & traffic generator UI
│   └── test_app.py                      # pytest unit tests
├── k8s/
│   ├── namespace.yaml                   # demo-app & monitoring namespaces
│   ├── app/                             # Deployment (2 replicas, probes) & NodePort Service
│   ├── prometheus/                      # RBAC, ConfigMap, Alert Rules, Deployment, Service
│   ├── kube-state-metrics/              # Cluster object & pod restart metrics
│   ├── node-exporter/                   # Node CPU & memory DaemonSet
│   └── grafana/                         # Datasource, dashboard provider, dashboard JSON ConfigMap
├── monitoring/                          # Local Docker Compose configs & source dashboard JSON
├── scripts/                             # One-command deploy & cleanup scripts (PS1 & Bash)
├── docker-compose.yml
├── LICENSE
└── README.md
```

---

## License

MIT License — see [LICENSE](LICENSE).
