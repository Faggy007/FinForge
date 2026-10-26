FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BACKEND_PORT=8000 \
    MOCKS_BASE_URL=http://mocks:8001 \
    DEMO_RESET_ON_START=true

# requirements.txt — pinned runtime (включая openpyxl для export.xlsx)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -c "import openpyxl, fastapi, sqlalchemy, httpx, pydantic_settings"

COPY app ./app
RUN mkdir -p /app/data

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=35s --retries=12 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${BACKEND_PORT}"]
