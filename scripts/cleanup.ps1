$ErrorActionPreference = "Continue"

Write-Host "==> Removing Kubernetes monitoring demo resources..." -ForegroundColor Cyan
kubectl delete -f k8s/grafana/ --ignore-not-found
kubectl delete -f k8s/prometheus/ --ignore-not-found
kubectl delete -f k8s/node-exporter/ --ignore-not-found
kubectl delete -f k8s/kube-state-metrics/ --ignore-not-found
kubectl delete -f k8s/app/ --ignore-not-found
kubectl delete -f k8s/namespace.yaml --ignore-not-found
Write-Host "Cleanup complete." -ForegroundColor Green
