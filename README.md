# Задание 4. Kubernetes

Калькулятор арифметических выражений. Backend (FastAPI, 3 реплики) слушает внутренний порт 8000 и доступен только внутри кластера через Service типа ClusterIP. Frontend (nginx, 2 реплики) слушает внешний порт и проксирует запросы `/api/` в backend. Service frontend типа LoadBalancer получает EXTERNAL-IP через `minikube tunnel`, снаружи кластера frontend доступен по `http://127.0.0.1:8080`.

## Запуск

```bash
./scripts/up.sh
```

Скрипт запускает minikube (профиль `k8s-demo`, драйвер Docker), собирает образы, загружает их в кластер и применяет YAML из `k8s/`.

LoadBalancer в minikube начинает работать после туннеля. Запустите его в отдельном терминале и оставьте открытым:

```bash
minikube tunnel -p k8s-demo
```

Внешний IP frontend:

```bash
kubectl get svc frontend -n k8s-demo
```

### Те же шаги вручную

```bash
minikube start -p k8s-demo --driver=docker --cpus=2 --memory=2048
docker build -t k8s-demo-backend:1.0.0 ./backend
docker build -t k8s-demo-frontend:1.0.0 ./frontend
minikube -p k8s-demo image load k8s-demo-backend:1.0.0 k8s-demo-frontend:1.0.0
kubectl config use-context k8s-demo
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/backend-deployment.yaml -f k8s/backend-service.yaml
kubectl rollout status deployment/backend -n k8s-demo
kubectl apply -f k8s/frontend-deployment.yaml -f k8s/frontend-service.yaml
kubectl rollout status deployment/frontend -n k8s-demo
minikube tunnel -p k8s-demo
```

## Проверка

Страница калькулятора: http://127.0.0.1:8080

![Калькулятор: результаты и имена подов](screenshots/01-calculator.png)

```bash
kubectl get pods,svc -n k8s-demo
curl -s -X POST http://127.0.0.1:8080/api/calc \
  -H 'Content-Type: application/json' \
  -d '{"expression":"(2+3)*4"}'
```

Ответ содержит результат и имя пода, который его посчитал. Разные имена подов показывают балансировку по трём репликам backend.

## Остановка

```bash
./scripts/down.sh
```

Требования: Docker, `kubectl`, `minikube` (`brew install minikube`).
