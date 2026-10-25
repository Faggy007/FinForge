# Описание API

Интерактивный OpenAPI/Swagger:

- Backend: http://127.0.0.1:8000/docs · экспорт [`openapi-backend.json`](openapi-backend.json)
- Mocks: http://127.0.0.1:8001/docs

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
| dashboard | `GET /dashboard`, `POST /dashboard/reset-demo` | Сводка + демо-сценарии gap/stable/growth |
| forecast | `GET /forecast` | Прогноз и alarm levels |
| financing | `GET /financing/recommendations`, `POST /financing/options/search` | Подбор и котировки |
| loan-applications | `POST .../express`, `POST .../submit`, `POST .../sign` | Кредитный конвейер |
| cash-flow | календарь, `GET /cash-flow/export.xlsx`, simulation | Платежи, Excel-реестр из БД, стенд симуляции |
| feed | `GET /feed` | Персональная лента событий |
| organization | счета, контрагенты, ledger | Профиль и источники данных |

## Моки `/internal/...`

| Префикс | Роль в сквозном пути |
|---------|----------------------|
| `/internal/customer-data/v1` | Счета и транзакции |
| `/internal/company-verification/v1` | ФНС / ЕГРЮЛ |
| `/internal/credit-bureau/v1` | БКИ |
| `/internal/product-catalog/v1` | Продукты и quotes |
| `/internal/loan-origination/v1` | Приём заявки банком |

Коллекция запросов: [`http/finforge.http`](http/finforge.http) (VS Code REST Client / совместимые клиенты).
