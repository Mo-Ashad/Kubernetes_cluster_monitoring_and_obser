$ErrorActionPreference = "Stop"

$AppImage = "k8s-monitored-app:1.0.0"

Write-Host "==> Checking kubectl..." -ForegroundColor Cyan
if (-not (Get-Command kubectl -ErrorAction SilentlyContinue)) {
    throw "kubectl is not installed or not in PATH."
}

$useMinikube = $false
if (Get-Command minikube -ErrorAction SilentlyContinue) {
    $null = minikube status 2>$null
    if ($LASTEXITCODE -eq 0) {
        $useMinikube = $true
    }
}

if ($useMinikube) {
    Write-Host "==> Building image directly inside Minikube..." -ForegroundColor Cyan
    minikube image build -t $AppImage ./app
    if ($LASTEXITCODE -ne 0) { throw "Failed to build image inside Minikube." }
} else {
    Write-Host "==> Building Docker image locally..." -ForegroundColor Cyan
    docker build -t $AppImage ./app
    if ($LASTEXITCODE -ne 0) { throw "Failed to build Docker image." }
}

Write-Host "==> Applying Kubernetes manifests..." -ForegroundColor Cyan
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/app/
kubectl apply -f k8s/kube-state-metrics/
kubectl apply -f k8s/node-exporter/
kubectl apply -f k8s/prometheus/
kubectl apply -f k8s/grafana/

Write-Host "==> Waiting for deployments to become ready..." -ForegroundColor Cyan
kubectl rollout status deployment/demo-app -n demo-app --timeout=120s
kubectl rollout status deployment/kube-state-metrics -n monitoring --timeout=120s
kubectl rollout status deployment/prometheus -n monitoring --timeout=120s
kubectl rollout status deployment/grafana -n monitoring --timeout=120s

Write-Host ""
Write-Host "Deployment complete!" -ForegroundColor Green
Write-Host "Access services via port-forwarding:"
Write-Host "  Demo App   : kubectl port-forward -n demo-app svc/demo-app 5000:80"
Write-Host "  Prometheus : kubectl port-forward -n monitoring svc/prometheus 9090:9090"
Write-Host "  Grafana    : kubectl port-forward -n monitoring svc/grafana 3000:3000  (admin / admin)"
