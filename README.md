# Задание 3. Docker

PostgreSQL в одном контейнере, FastAPI в другом. Точка входа читает и сохраняет записи в базу по имени сервиса `db` внутри сети Docker. Данные лежат в named volume и остаются после перезапуска контейнеров.

## Запуск

```bash
cp .env.example .env
docker compose up -d --build
```

## Проверка

Страница со списком записей: http://localhost:8000

![Страница со списком записей](screenshots/01-page.png)

Добавляем запись и запрашиваем список через API.

```bash
curl -s -X POST localhost:8000/items \
  -H 'Content-Type: application/json' \
  -d '{"name":"четвёртая запись"}'
curl -s localhost:8000/items
```

## Остановка

```bash
docker compose down       # данные сохраняются
docker compose down -v    # удалить и данные
```

Требования: Docker, Docker Compose v2, `curl`.
