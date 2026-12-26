#!/usr/bin/env bash
set -euo pipefail

APP_IMAGE="k8s-monitored-app:1.0.0"

echo "==> Checking prerequisites..."
command -v kubectl >/dev/null 2>&1 || { echo "kubectl not found"; exit 1; }

if command -v minikube >/dev/null 2>&1 && minikube status >/dev/null 2>&1; then
  echo "==> Building image directly inside Minikube..."
  minikube image build -t "${APP_IMAGE}" ./app
else
  echo "==> Building Docker image locally..."
  docker build -t "${APP_IMAGE}" ./app
  if command -v kind >/dev/null 2>&1 && kind get clusters 2>/dev/null | grep -q .; then
    CLUSTER=$(kind get clusters | head -n 1)
    echo "==> Loading image into Kind cluster: ${CLUSTER}"
    kind load docker-image "${APP_IMAGE}" --name "${CLUSTER}"
  fi
fi

echo "==> Applying Kubernetes manifests..."
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/app/
kubectl apply -f k8s/kube-state-metrics/
kubectl apply -f k8s/node-exporter/
kubectl apply -f k8s/prometheus/
kubectl apply -f k8s/grafana/

echo "==> Waiting for deployments to become ready..."
kubectl rollout status deployment/demo-app -n demo-app --timeout=120s
kubectl rollout status deployment/kube-state-metrics -n monitoring --timeout=120s
kubectl rollout status deployment/prometheus -n monitoring --timeout=120s
kubectl rollout status deployment/grafana -n monitoring --timeout=120s

echo ""
echo "Deployment complete!"
echo "If using Minikube, run:"
echo "  minikube service demo-app -n demo-app --url"
echo "  minikube service prometheus -n monitoring --url"
echo "  minikube service grafana -n monitoring --url   (login: admin / admin)"
echo ""
echo "Or use port-forwarding:"
echo "  kubectl port-forward -n demo-app svc/demo-app 5000:80"
echo "  kubectl port-forward -n monitoring svc/prometheus 9090:9090"
echo "  kubectl port-forward -n monitoring svc/grafana 3000:3000"
