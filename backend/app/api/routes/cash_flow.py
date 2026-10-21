from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services import event_service

router = APIRouter(prefix="/cash-flow", tags=["cash-flow"])


@router.get("/events")
def get_events(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[str | None, Query(alias="from")] = None,
    date_to: Annotated[str | None, Query(alias="to")] = None,
):
    return event_service.list_events(db, ctx, date_from, date_to)


@router.post("/events", status_code=201)
def create_event(
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return event_service.create_event(db, ctx, payload)


@router.patch("/events/{event_id}")
def patch_event(
    event_id: str,
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return event_service.patch_event(db, ctx, event_id, payload)


@router.post("/events/{event_id}/matches")
def match_event(
    event_id: str,
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return event_service.match_event(db, ctx, event_id, payload)


@router.post("/events/{event_id}/confirm")
def confirm_event(
    event_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return event_service.confirm_event(db, ctx, event_id)
