from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services import event_service
from app.services import simulation_service

router = APIRouter(prefix="/cash-flow", tags=["cash-flow"])


class EventMatchRequest(BaseModel):
    transactionId: str | None = None
    transactionIds: list[str] = Field(default_factory=list)
    matchedAmount: int | None = Field(default=None, gt=0)


class SimulationRunRequest(BaseModel):
    scenario: str
    potentialDate: str
    bankDate: str
    amount: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=255)
    counterpartyName: str = Field(min_length=1, max_length=255)
    reference: str = Field(min_length=1, max_length=255)
    autoMatch: bool = True
    createPotential: bool = True


class SimulationClockRequest(BaseModel):
    currentDate: str = Field(min_length=10, max_length=10)


@router.get("/events")
def get_events(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[str | None, Query(alias="from")] = None,
    date_to: Annotated[str | None, Query(alias="to")] = None,
):
    return event_service.list_events(db, ctx, date_from, date_to)


@router.get("/simulation/scenarios")
def get_simulation_scenarios():
    return simulation_service.list_scenarios()


@router.get("/simulation/clock")
def get_simulation_clock():
    return simulation_service.get_clock()


@router.put("/simulation/clock")
def set_simulation_clock(payload: SimulationClockRequest):
    return simulation_service.set_clock(payload.currentDate)


@router.post("/simulation/run", status_code=201)
def run_simulation(
    payload: SimulationRunRequest,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return simulation_service.run_scenario(db, ctx, payload.model_dump())


@router.post("/simulation/risk-scenarios/{level}")
def apply_risk_scenario(
    level: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return simulation_service.apply_risk_scenario(db, ctx, level)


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
    payload: EventMatchRequest,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    _ = idempotency_key
    return event_service.match_event(db, ctx, event_id, payload.model_dump())


@router.get("/events/{event_id}/match-candidates")
def get_match_candidates(
    event_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return event_service.list_match_candidates(db, ctx, event_id)


@router.post("/events/{event_id}/confirm")
def confirm_event(
    event_id: str,
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return event_service.confirm_event(db, ctx, event_id)
