from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services import financing_service, simulation_service

router = APIRouter(prefix="/financing", tags=["financing"])


@router.get("/recommendations")
def get_recommendations(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return financing_service.list_recommendations(db, ctx)


@router.post("/intents", status_code=201)
def create_intent(
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return financing_service.create_intent(db, ctx, payload)


@router.post("/options/search", status_code=201)
def search_options(
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return financing_service.search_options(db, ctx, payload)


@router.post("/simulations", status_code=201)
def create_simulation(
    payload: dict,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return simulation_service.create_simulation(db, ctx, payload)
