#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

PROFILE="${PROFILE:-k8s-demo}"
NAMESPACE="k8s-demo"
BACKEND_IMAGE="k8s-demo-backend:1.0.0"
FRONTEND_IMAGE="k8s-demo-frontend:1.0.0"

echo "==> Starting minikube profile $PROFILE"
minikube start -p "$PROFILE" --driver=docker --cpus=2 --memory=2048
kubectl config use-context "$PROFILE" >/dev/null
kubectl rollout status deployment/coredns -n kube-system --timeout=300s

echo "==> Building images"
docker build -t "$BACKEND_IMAGE" ./backend
docker build -t "$FRONTEND_IMAGE" ./frontend

echo "==> Loading images into minikube"
minikube -p "$PROFILE" image load "$BACKEND_IMAGE" "$FRONTEND_IMAGE"

echo "==> Deploying backend"
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/backend-deployment.yaml -f k8s/backend-service.yaml
kubectl rollout restart deployment/backend -n "$NAMESPACE"
kubectl rollout status deployment/backend -n "$NAMESPACE" --timeout=180s

echo "==> Deploying frontend"
kubectl apply -f k8s/frontend-deployment.yaml -f k8s/frontend-service.yaml
kubectl rollout restart deployment/frontend -n "$NAMESPACE"
kubectl rollout status deployment/frontend -n "$NAMESPACE" --timeout=180s

echo
kubectl get service frontend -n "$NAMESPACE"
echo
echo "Запустите в отдельном терминале: minikube tunnel -p $PROFILE"
echo "После этого frontend откроется по адресу http://EXTERNAL-IP:8080 из колонки выше."
