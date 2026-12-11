# FastAPI Microservices

Два независимых микросервиса на FastAPI + SQLite, упакованных в Docker.

- **ToDo Service** — CRUD-сервис задач (порт 8000)
- **Short URL Service** — сокращение ссылок с редиректом (порт 8001)

Сервисы не связаны между собой: разные процессы, базы данных, Docker-образы и тома.

## Структура проекта

    my-fastapi-project/
    ├── todo_app/
    │   ├── main.py
    │   ├── requirements.txt
    │   ├── Dockerfile
    │   └── .dockerignore
    ├── shorturl_app/
    │   ├── main.py
    │   ├── requirements.txt
    │   ├── Dockerfile
    │   └── .dockerignore
    └── README.md

## Локальный запуск

### ToDo (порт 8000)

    cd todo_app
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000

### Short URL (порт 8001)

    cd shorturl_app
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8001

Документация: http://localhost:8000/docs и http://localhost:8001/docs

## Запуск через Docker

### Из локальных образов

    docker volume create todo_data
    docker volume create shorturl_data
    docker build -t todo-service:local ./todo_app
    docker build -t shorturl-service:local ./shorturl_app
    docker run -d --name todo -p 8000:80 -v todo_data:/app/data todo-service:local
    docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data shorturl-service:local

### Из Docker Hub

    docker volume create todo_data
    docker volume create shorturl_data
    docker run -d --name todo -p 8000:80 -v todo_data:/app/data eggorbel/todo-service:latest
    docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data eggorbel/shorturl-service:latest

Внутри контейнера приложение слушает порт 80, наружу проброшен на 8000/8001. Данные SQLite хранятся в именованных томах и переживают удаление контейнера.

## Эндпоинты

### ToDo Service (:8000)

| Метод | Путь | Описание |
|-------|------|----------|
| POST | /items | Создать задачу |
| GET | /items | Список всех задач |
| GET | /items/{item_id} | Получить задачу по ID |
| PUT | /items/{item_id} | Полностью обновить задачу |
| DELETE | /items/{item_id} | Удалить задачу |

Модель задачи:

    {"id": 1, "title": "Купить хлеб", "description": "Ржаной", "completed": false}

### Short URL Service (:8001)

| Метод | Путь | Описание |
|-------|------|----------|
| POST | /shorten | Сократить ссылку |
| GET | /{short_id} | Редирект на полный URL (307) |
| GET | /stats/{short_id} | Информация о ссылке |

Короткий ID — 6 случайных символов (base62), генерируется через secrets. URL валидируется типом HttpUrl (принимает http/https).

## Примеры запросов

    curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d "{\"title\":\"Купить хлеб\"}"
    curl http://localhost:8000/items
    curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d "{\"url\":\"https://github.com\"}"
    curl -i http://localhost:8001/aB3xK9
    curl http://localhost:8001/stats/aB3xK9

## Проверка сохранности данных

    docker stop todo
    docker rm todo
    docker run -d --name todo -p 8000:80 -v todo_data:/app/data eggorbel/todo-service:latest
    curl http://localhost:8000/items

Том todo_data живёт отдельно от контейнера, поэтому удаление контейнера не затрагивает базу.

## Docker Hub

- ToDo: https://hub.docker.com/r/eggorbel/todo-service
- Short URL: https://hub.docker.com/r/eggorbel/shorturl-service

## Технологии

Python 3.13 · FastAPI · Uvicorn · Pydantic · SQLite · Docker
