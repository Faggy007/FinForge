from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataError
from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services.dashboard_service import build_dashboard
from app.services.sync_service import sync_organization

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def get_dashboard(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    forecast_days: Annotated[int, Query(alias="forecastDays")] = 60,
    stress_percent: Annotated[int, Query(alias="stressPercent")] = 0,
):
    if forecast_days not in (30, 60, 90):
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
        return build_dashboard(
            db, ctx, forecast_days=forecast_days, stress_percent=stress_percent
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


@router.post("/dashboard/sync")
def sync_dashboard(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    try:
        result = sync_organization(db, ctx)
    except CustomerDataError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "DATA_UNAVAILABLE",
                "message": str(exc),
                "correlationId": ctx.correlation_id,
            },
        ) from exc

    synced_at = result["syncedAt"]
    return {
        "status": "COMPLETED",
        "completedAt": synced_at.isoformat() if hasattr(synced_at, "isoformat") else synced_at,
    }


@router.post("/dashboard/reset-demo")
def reset_demo(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    scenario: Annotated[str, Query()] = "gap",
):
    """Сброс демо: gap | growth | stable — календарь, остаток, отмена заявок."""
    from app.services.seed import reset_demo as reset_demo_state

    scen = (scenario or "gap").lower().strip()
    if scen not in {"gap", "growth", "stable"}:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_SCENARIO",
                "message": "Допустимы значения scenario: gap, growth, stable",
                "correlationId": ctx.correlation_id,
            },
        )
    stats = reset_demo_state(db, ctx.organization_id, scenario=scen)
    return {"status": "RESET", **stats}
