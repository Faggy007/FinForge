from fastapi import APIRouter

router = APIRouter(prefix="/forecast")


@router.get("/cashflow")
def get_cashflow(company_id: str = "demo-healthy", horizon_days: int = 60):
    """Прогноз остатков и кассовый разрыв. Пока заглушка."""
    return {
        "company_id": company_id,
        "horizon_days": horizon_days,
        "status": "not_implemented",
    }


@router.post("/overrides")
def save_overrides(payload: dict):
    """Правки пользователя: будущие поступления/расходы, резерв, другие банки."""
    return {"status": "accepted", "received_keys": list(payload.keys())}
