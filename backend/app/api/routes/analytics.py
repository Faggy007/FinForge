from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.domain.analytics import monthly_cash_flow
from app.services.dashboard_service import ensure_synced, _as_of

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/cash-flow")
def get_cash_flow_analytics(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    months: Annotated[int, Query(ge=1, le=24)] = 6,
):
    snapshot = ensure_synced(db, ctx)
    return monthly_cash_flow(snapshot["transactions"], months=months, as_of=_as_of(db, ctx.organization_id))
