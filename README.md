# Задание 6. RabbitMQ

Producer периодически публикует задания на расчёт в RabbitMQ: topic exchange `calc.tasks`, routing key `calc.<операция>`. Consumer считает `add`, `sub`, `mul`, `div`, пишет результат в журнал, а неуспешные задания отклоняет в DLQ `calc.dlq`.

## Запуск

```bash
cp .env.example .env
docker compose up -d --build
```

Веб-интерфейс RabbitMQ: http://localhost:15672, логин `app`, пароль `app_password`.

## Проверка

Очереди `calc.jobs` и `calc.dlq`. В DLQ попадают задания, которые consumer отклонил.

![Очереди calc.jobs и calc.dlq](screenshots/01-queues.png)

Сообщение в DLQ: причина `rejected`, исходная очередь `calc.jobs`, routing key `calc.div`.

![Сообщение в DLQ с причиной rejected](screenshots/02-dlq.png)

Журнал producer и consumer:

```bash
docker compose logs -f producer consumer
```

## Остановка

```bash
docker compose down       # данные RabbitMQ сохраняются
docker compose down -v    # удалить очередь и volume
```

Требования: Docker, Docker Compose v2, `curl`.
