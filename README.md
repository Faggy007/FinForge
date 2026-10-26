# FinForge — умный кредитный кабинет МСБ

Продукт трека **«Умный кредитный кабинет для малого и среднего бизнеса»** (Альфа-Хак).

Кабинет заранее показывает кассовый разрыв, объясняет причины и предлагает **три альтернативы** (перенос платежа / факторинг / экспресс-овердрафт) с честной оценкой переплаты. После выбора запускается кредитный конвейер с проверками ФНС и БКИ на банковских моках.

---

## Что поднимается одним запуском

| Сервис | Порт | Назначение |
|--------|------|------------|
| **Frontend** (Vue 3) | `8080` (Docker) / `5173` (локально) | Кабинет ФинДиректора |
| **Backend** (FastAPI) | `8000` | Прогноз, дашборд, заявки, SQLite-ledger |
| **Mocks** (FastAPI) | `8001` | Customer Data, ФНС, БКИ, каталог продуктов, loan origination |

---

## Быстрый старт (рекомендуется жюри)

### Вариант A — Docker Compose (один файл)

Нужны Docker Desktop / Docker Engine + Compose v2.

```bash
docker compose up --build
```

Открыть кабинет: **http://127.0.0.1:8080**

Дождитесь healthy у всех трёх сервисов (`docker compose ps`). При старте backend
автоматически делает **полный reset** демо в сценарий gap (−860 000 ₽).

Остановка:

```bash
docker compose down
```

Полный сброс volume SQLite (если нужно «с нуля»):

```bash
docker compose down -v
docker compose up --build
```

Проверка «сервис жив»:

- Frontend: http://127.0.0.1:8080/
- Backend health: http://127.0.0.1:8000/health
- Mocks health: http://127.0.0.1:8001/health
- OpenAPI: http://127.0.0.1:8000/docs · http://127.0.0.1:8001/docs · http://127.0.0.1:8080/docs

### Вариант B — без Docker (Windows)

Нужны **Python 3.12+**, **Node.js 20+**, npm.

```powershell
.\start-all.ps1
```

Кабинет: **http://127.0.0.1:5173**

Остановка:

```powershell
.\stop-all.ps1
```

### Вариант B — без Docker (macOS / Linux)

```bash
chmod +x start-all.sh stop-all.sh
./start-all.sh
```

Остановка: `./stop-all.sh`

---

## Демо за 3 минуты (эталонный путь)

Тестовый клиент уже зашит: организация `org-1842`, пользователь Алексей Соколов. Дата демо: **2026-10-21** (`AS_OF_DATE`).

1. Откройте кабинет (демо по умолчанию — кассовый разрыв).
2. На радаре: баннер дефицита, красная зона на графике, блок **«Почему возникает разрыв»**, справа **3 способа** (перенос 0 ₽ / факторинг ~12 000 ₽ / овердрафт с переплатой от суммы разрыва).
3. Выберите **«Запросить овердрафт»** → согласие → отправка в конвейер.
4. Дождитесь решения банка (реальные HTTP-запросы к мокам ФНС и БКИ на `:8001`).
5. Код подтверждения: **`1234`** → подписать и открыть лимит.
6. График и баннер переходят в «разрыв ликвидирован», минимум прогноза ≥ 0. Лента фиксирует статусы заявки.

Расширенный стенд: вкладка **«Симуляция»** (дата системы, уровни тревоги, сверка план↔факт, сценарии).

Сброс демо: `POST /api/dashboard/reset-demo?scenario=gap|stable|growth`, перезапуск контейнера backend
(`DEMO_RESET_ON_START=true`) или risk-кнопка «Сбросить сценарии» во вкладке «Симуляция».

Демо-р/с: `acc-4821` / `•••• 4821` (как в Customer Data mock).

---


## Архитектура

```text
Браузер
   │  /api  (Vite proxy или nginx)
   ▼
Frontend (:5173 / :8080)
   │
   ▼
Backend FastAPI (:8000)  ──SQLite──► ./backend/data
   │
   │  HTTP + Bearer demo-service-token
   ▼
Mocks (:8001)
   ├─ /internal/customer-data/v1
   ├─ /internal/company-verification/v1   (ФНС / ЕГРЮЛ)
   ├─ /internal/credit-bureau/v1          (БКИ)
   ├─ /internal/product-catalog/v1
   └─ /internal/loan-origination/v1
```

Заголовки контекста организации (с демо-fallback):

```http
X-User-Id: user-731
X-Organization-Id: org-1842
X-Session-Id: session-501
X-Correlation-Id: <uuid>
```

---

## Настройки

Шаблон переменных: [`.env.example`](.env.example). Для локального backend можно скопировать в `backend/.env`.

| Переменная | По умолчанию | Смысл |
|------------|--------------|--------|
| `MOCKS_BASE_URL` | `http://127.0.0.1:8001` | В Docker: `http://mocks:8001` |
| `MOCKS_SERVICE_TOKEN` | `demo-service-token` | Сервисный токен к мокам |
| `AS_OF_DATE` | `2026-10-21` | «Сегодня» для демо-календаря |
| `DATABASE_URL` | `sqlite:///./data/app.db` | Локальная БД ledger |
| `DEMO_RESET_ON_START` | `false` локально / `true` в Docker | Полный `reset_demo(gap)` при старте backend |

---

## Что настоящее / что упрощено

| Слой | Статус |
|------|--------|
| Прогноз cash-flow, уровни тревоги, платежный календарь | Реальная логика в backend |
| Заявки, статусы, подпись ПЭП (код `1234`) | Реальный API + UI-симуляция SMS |
| ФНС, БКИ, customer data, loan origination | **Имитация** HTTP-моками (`mocks/`) |
| 1С / выписка р/с | Демо-данные и sync с ledger, не прод-интеграция |
| LLM / чат-боты | **Не используются** (детерминированные правила) |

---

## Сторонние зависимости

Полный перечень и смоделированные интеграции — в [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES).

- **Python:** FastAPI, Uvicorn, Pydantic, SQLAlchemy, HTTPX — `requirements.txt` + `*.lock`
- **Frontend:** Vue 3, Vite, Chart.js, Tailwind, Sass — `package.json` + `package-lock.json`
- **Инфра:** Docker / nginx (образ frontend)
- **Моки банковских систем:** код в `mocks/` (автономный запуск без контуров банка)

---

## Разработка по частям

```powershell
# только моки
cd mocks; .\.venv\Scripts\python -m uvicorn app.main:app --port 8001

# только backend (моки уже запущены)
cd backend; .\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000

# только frontend
cd frontend; npm run dev
```

Тесты backend:

```powershell
cd backend
.\.venv\Scripts\python -m pytest -q
```

Подробнее: [`backend/README.md`](backend/README.md).

---

## Документация для проверки (требования кейса)

| Материал | Путь |
|----------|------|
| Архитектурная схема | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) |
| Описание API | [`docs/API.md`](docs/API.md) |
| OpenAPI (экспорт) | [`docs/openapi-backend.json`](docs/openapi-backend.json) · live `/docs` |
| Коллекция запросов | [`docs/http/finforge.http`](docs/http/finforge.http) |
| Диаграмма состояний заявки | [`docs/APPLICATION_STATES.md`](docs/APPLICATION_STATES.md) |
| Модель данных | [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) |
| Тестовые сценарии | [`docs/TEST_SCENARIOS.md`](docs/TEST_SCENARIOS.md) |
| Сторонние компоненты | [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES) |

Lock-файлы версий: `frontend/package-lock.json`, `backend/requirements.lock`, `mocks/requirements.lock`.

---

## Структура репозитория

```text
FinForge/
├── docker-compose.yml      # один запуск всего стека
├── THIRD_PARTY_NOTICES     # сторонние компоненты и моки
├── docs/                   # архитектура, API, сценарии, OpenAPI
├── start-all.ps1 / .sh     # локальный запуск без Docker
├── stop-all.ps1 / .sh
├── README.md
├── frontend/               # Vue-кабинет
├── backend/                # FastAPI + SQLite
└── mocks/                  # банковские моки (:8001)
```
