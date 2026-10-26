# Описание API

Интерактивный OpenAPI/Swagger:

- Backend: http://127.0.0.1:8000/docs · экспорт [`openapi-backend.json`](openapi-backend.json)
- Mocks: http://127.0.0.1:8001/docs
- Через Docker-кабинет: http://127.0.0.1:8080/docs (прокси nginx → backend)

## Контекст запроса (демо)

```http
X-User-Id: user-731
X-Organization-Id: org-1842
X-Session-Id: session-501
X-Correlation-Id: <uuid>
```

К мокам дополнительно: `Authorization: Bearer demo-service-token`.

## Ключевые группы backend `/api`

| Группа | Примеры | Назначение |
|--------|---------|------------|
| dashboard | `GET /dashboard?forecastDays=30\|60\|90`, `POST /dashboard/sync`, `POST /dashboard/reset-demo?scenario=gap\|stable\|growth` | Сводка; sync ledger; демо |
| forecast | `GET /forecast?days=30\|60\|90` | Прогноз и alarm levels |
| financing | `GET /financing/recommendations`, `POST /financing/options/search` | Подбор и котировки |
| loan-applications | `POST .../drafts`, `POST .../restart-express`, `POST .../{id}/submit`, `POST .../{id}/sign` | Кредитный конвейер (алиасы `credit-applications/*`) |
| cash-flow | календарь, `GET /cash-flow/export.xlsx`, `/simulation/*` | Платежи, Excel, часы/risk/сверка |
| feed | `GET /feed` | Персональная лента событий |
| organization | контрагенты, data-sources, ledger | Профиль и источники данных |

## Моки `/internal/...`

| Префикс | Роль в сквозном пути |
|---------|----------------------|
| `/internal/customer-data/v1` | Счета и транзакции (р/с `acc-4821` / `…4821`) |
| `/internal/company-verification/v1` | ФНС / ЕГРЮЛ |
| `/internal/credit-bureau/v1` | БКИ |
| `/internal/product-catalog/v1` | Продукты и quotes |
| `/internal/loan-origination/v1` | Приём заявки банком |

Коллекция запросов: [`http/finforge.http`](http/finforge.http) (VS Code REST Client / совместимые клиенты).
