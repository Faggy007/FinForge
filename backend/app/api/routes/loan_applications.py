from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services import loan_application_service

router = APIRouter(prefix="/loan-applications", tags=["loan-applications"])
credit_router = APIRouter(prefix="/credit-applications", tags=["loan-applications"])


@router.get("/active")
@credit_router.get("/active")
def get_active_application(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return loan_application_service.get_active_application(db, ctx)


@router.post("/drafts", status_code=201)
def create_draft(
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return loan_application_service.create_draft(db, ctx, payload)


@router.post("/restart-express")
@credit_router.post("/restart-express")
def restart_express_simulation(
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    """Сбрасывает старые заявки/лимит и гоняет конвейер заново на сумму слайдера."""
    _ = idempotency_key
    return loan_application_service.restart_express_simulation(db, ctx, payload or {})


@router.patch("/{application_id}")
def patch_application(
    application_id: str,
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return loan_application_service.patch_draft(db, ctx, application_id, payload)


@router.post("/{application_id}/consents", status_code=201)
def add_consent(
    application_id: str,
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return loan_application_service.add_consent(db, ctx, application_id, payload)


@router.get("/{application_id}/review")
def review_application(
    application_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return loan_application_service.review_application(db, ctx, application_id)


@router.post("/{application_id}/submit")
def submit_application(
    application_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return loan_application_service.submit_application(db, ctx, application_id)


@router.get("/{application_id}")
def get_application(
    application_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return loan_application_service.get_application(db, ctx, application_id)


@router.post("/{application_id}/sign")
def sign_application(
    application_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return loan_application_service.sign_application(db, ctx, application_id)
