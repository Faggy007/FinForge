# Архитектура FinForge

## Обзор

Cloud-native прототип умного кредитного кабинета МСБ: клиентский путь
(потребность → продукт → заявка → решение → подпись → лимит) и внутренняя
обработка заявки объединены в один процесс без доступа к прод-системам банка.

```text
┌──────────────┐     /api      ┌─────────────────┐   HTTP+Bearer   ┌──────────────────┐
│  Frontend    │──────────────▶│  Backend        │────────────────▶│  Mocks (:8001)   │
│  Vue 3 SPA   │  nginx proxy  │  FastAPI+SQLite │                 │  Customer Data   │
│  :8080/:5173 │               │  :8000          │                 │  ФНС / БКИ       │
└──────────────┘               └────────┬────────┘                 │  Catalog / LOS   │
                                        │                          └──────────────────┘
                                        ▼
                                 SQLite ledger
                                 (счета, выписка,
                                  календарь, заявки)
```

## Компоненты

| Сервис | Технологии | Ответственность |
|--------|------------|-----------------|
| `frontend` | Vue 3, Vite, Chart.js, nginx | Кабинет: радар, лента, конвейер, финансирование |
| `backend` | FastAPI, SQLAlchemy, SQLite | Прогноз, демо-seed, заявки, скоринг-правила, sync |
| `mocks` | FastAPI | Автономные банковские интеграции |

## Потоки данных

1. **Синхронизация** — backend тянет счета/выписку из Customer Data Mock, кладёт в ledger, сидит календарь кассового разрыва.
2. **Прогноз** — детерминированный cash-flow engine → alarm level, drivers, gap.
3. **Выбор продукта** — recommendations → options/search (Product Catalog Mock quotes).
4. **Конвейер** — consent → submit → ФНС + БКИ → decision → SMS-ПЭП `1234` → ISSUED; лимит сдвигает прогноз.

## Enterprise-аспекты (упрощённо)

- Контракты API (OpenAPI), correlation id, идемпотентность на ключевых POST.
- Сервисный токен к мокам, изоляция org в заголовках.
- Healthchecks, Docker Compose, воспроизводимые lock-файлы.
- Отказоустойчивость моков: локальный процесс, без внешних SLA.

Подробнее: [API.md](API.md), [DATA_MODEL.md](DATA_MODEL.md), [APPLICATION_STATES.md](APPLICATION_STATES.md).
