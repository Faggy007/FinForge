FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MOCKS_PORT=8001

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -c "import fastapi, uvicorn"

COPY app ./app

EXPOSE 8001

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=10 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health')"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${MOCKS_PORT}"]
