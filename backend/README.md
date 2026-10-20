# Backend

Python / FastAPI. Считает финансы, ведёт заявки, ходит в `mocks`.

## Локально

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Swagger: http://localhost:8000/docs

## Что здесь лежит

- `app/api` — HTTP для фронта
- `app/domain` — cash flow, gap, stress, match продуктов
- `app/services` — оркестрация и клиенты к мокам
- `app/schemas` — pydantic-модели ответов
- `app/db` — хранение заявок / оверрайдов / событий
