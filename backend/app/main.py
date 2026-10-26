from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.router import api_router
from app.config import settings
from app.db.session import SessionLocal, init_db
from app.services.simulation_service import clear_temporary_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        clear_temporary_data(db)
        # Docker/жюри: полный reset к gap на старте контейнера — иначе volume
        # копит старые выдачи, отказы и ленту. Локально флаг по умолчанию false
        # (uvicorn --reload не срывает заявку на подписи).
        if settings.demo_reset_on_start:
            from app.services.seed import reset_demo

            reset_demo(db, settings.default_organization_id, scenario="gap")
    yield


tags_metadata = [
    {
        "name": "dashboard",
        "description": "Сводный финансовый дашборд, синхронизация счетов и переключение демо-сценариев.",
    },
    {
        "name": "forecast",
        "description": "Предиктивный расчет кассовых разрывов, уровни тревоги (Alarm Levels) и горизонты планирования.",
    },
    {
        "name": "cash-flow",
        "description": "Платежный календарь, управление операциями, автосверка и симуляция временной шкалы.",
    },
    {
        "name": "financing",
        "description": "Интеллектуальный подбор финансирования, некредитные альтернативы и расчет стоимости продуктов.",
    },
    {
        "name": "loan-applications",
        "description": "Сквозной цифровой конвейер: предзаполнение из ЕГРЮЛ, скоринг в БКИ/ФНС и подписание по СМС.",
    },
    {
        "name": "analytics",
        "description": "Ретроспективный анализ денежных потоков и долговой нагрузки бизнеса (DSR).",
    },
    {
        "name": "organization",
        "description": "Данные компании, реестр контрагентов, источники банковских выписок и локальный Ledger.",
    },
    {
        "name": "feed",
        "description": "Персональная смарт-лента событий, скоринг-статусов и предложений банка.",
    },
    {
        "name": "system",
        "description": "Системные проверки работоспособности сервиса (Healthcheck).",
    },
]

app = FastAPI(
    title="FinForge API — Умный кредитный кабинет МСБ",
    version="0.2.0",
    description="Сквозной REST API для предиктивного финансового кабинета Альфа-Банка: радар ликвидности, Explainable AI скоринг, банковские моки и кредитный конвейер.",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["system"], summary="Проверка доступности сервиса")
@app.get("/api/health", tags=["system"], summary="Проверка доступности сервиса (через /api)")
def health():
    return {"status": "ok", "service": "finforge-backend"}
