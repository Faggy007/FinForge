from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import admin, company_verification, credit_bureau, customer_data, loan_origination, product_catalog


app = FastAPI(
    title="Smart Credit Cabinet — Mock Services",
    version="0.1.0",
    description="Пять реалистичных моков и тестовый оркестратор кредитного процесса.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost",
        "http://127.0.0.1",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(customer_data.router)
app.include_router(product_catalog.router)
app.include_router(company_verification.router)
app.include_router(credit_bureau.router)
app.include_router(loan_origination.router)
app.include_router(admin.router)


@app.get("/health", tags=["System"])
async def health() -> dict:
    return {"status": "ok", "service": "mock-services", "port": 8001}

