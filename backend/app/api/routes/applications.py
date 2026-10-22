from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services import loan_application_service

router = APIRouter(prefix="/credit-applications", tags=["credit-applications"])


@router.get("/active")
def get_active_application(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return loan_application_service.get_active_application(db, ctx)
