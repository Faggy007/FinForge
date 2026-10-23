# Backend

FastAPI-сервис умного кредитного кабинета.

Считает прогноз и уровни тревоги, отдаёт дашборд и платежный календарь.
Банковские данные берёт по HTTP из моков (`Customer Data` на `:8001`).

> Для жюри и демо предпочитайте **один запуск из корня**: `docker compose up --build` или `.\start-all.ps1` (см. [README](../README.md)).

## Локально (только backend)

Нужен Python 3.12+ и запущенные моки из `../mocks` (порт 8001):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Swagger: http://127.0.0.1:8000/docs

## Основные ручки

```text
GET  /api/dashboard?forecastDays=60
POST /api/dashboard/sync
GET  /api/forecast?days=60
GET  /api/cash-flow/events
POST /api/cash-flow/events
PATCH /api/cash-flow/events/{id}
POST /api/cash-flow/events/{id}/confirm
POST /api/cash-flow/events/{id}/matches
GET  /api/analytics/cash-flow?months=6
GET  /api/feed
GET  /api/credit-applications/active
GET  /api/financing/recommendations
POST /api/financing/intents
POST /api/financing/options/search
```


Контекст организации (с fallback на демо):

```http
X-User-Id: user-731
X-Organization-Id: org-1842
X-Session-Id: session-501
X-Correlation-Id: <uuid>
```

К мокам уходит `Authorization: Bearer demo-service-token`.

## Docker

```powershell
docker build -t finforge-backend .
docker run --rm -p 8000:8000 -e MOCKS_BASE_URL=http://host.docker.internal:8001 finforge-backend
```
