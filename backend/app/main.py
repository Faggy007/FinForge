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
    yield


app = FastAPI(
    title="FinForge API",
    version="0.2.0",
    description="Умный кредитный кабинет: дашборд, прогноз, платежный календарь",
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


@app.get("/")
def root():
    return RedirectResponse(url="/docs")


@app.get("/health")
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "finforge-backend"}
