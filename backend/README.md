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
POST /api/dashboard/reset-demo?scenario=gap|stable|growth
GET  /api/forecast?days=60
GET  /api/cash-flow/events
POST /api/cash-flow/events
PATCH /api/cash-flow/events/{id}
POST /api/cash-flow/events/{id}/matches
GET  /api/cash-flow/export.xlsx
GET  /api/cash-flow/simulation/scenarios
GET|PUT /api/cash-flow/simulation/clock
POST /api/cash-flow/simulation/run
POST /api/cash-flow/simulation/risk-scenarios/{level}
GET  /api/analytics/cash-flow?months=6
GET  /api/feed
GET  /api/loan-applications/active
POST /api/loan-applications/drafts
POST /api/loan-applications/restart-express
POST /api/loan-applications/{id}/consents
POST /api/loan-applications/{id}/submit
POST /api/loan-applications/{id}/sign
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
# из корня репозитория (рекомендуется)
docker compose up --build

# только backend-образ
cd backend
docker build -t finforge-backend .
docker run --rm -p 8000:8000 -e MOCKS_BASE_URL=http://host.docker.internal:8001 finforge-backend
```

`DEMO_RESET_ON_START=true` (по умолчанию в образе и в compose) при старте вызывает полный `reset_demo(gap)`.
