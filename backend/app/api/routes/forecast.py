from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataError
from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services.dashboard_service import build_forecast_response

router = APIRouter(tags=["forecast"])


@router.get("/forecast")
def get_forecast(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    days: Annotated[int, Query()] = 60,
    stress_percent: Annotated[int, Query(alias="stressPercent")] = 0,
):
    if days not in (30, 60, 90):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_FORECAST_DAYS",
                "message": "Допустимы значения 30, 60 или 90",
                "correlationId": ctx.correlation_id,
            },
        )
    if stress_percent not in (0, 10, 20):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_STRESS",
                "message": "Допустимы значения stressPercent: 0, 10, 20",
                "correlationId": ctx.correlation_id,
            },
        )
    try:
        return build_forecast_response(
            db, ctx, days=days, stress_percent=stress_percent
        )
    except CustomerDataError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "DATA_UNAVAILABLE",
                "message": str(exc),
                "correlationId": ctx.correlation_id,
            },
        ) from exc
