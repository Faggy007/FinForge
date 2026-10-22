"""Профиль организации: контрагенты, источники данных, операции ledger."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import BankContext, get_bank_context
from app.services import ledger_service

router = APIRouter(prefix="/organization", tags=["organization"])


@router.get("/counterparties")
def get_counterparties(
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    ledger_service.seed_counterparties(db, ctx.organization_id)
    db.commit()
    return {"items": ledger_service.list_counterparties(db, ctx.organization_id)}


@router.post("/counterparties")
def post_counterparty(
    payload: dict,
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    if not (payload.get("name") or "").strip():
        raise HTTPException(status_code=400, detail="Укажите название контрагента")
    item = ledger_service.create_counterparty(db, ctx.organization_id, payload)
    return {"item": item}


@router.delete("/counterparties/{counterparty_id}")
def remove_counterparty(
    counterparty_id: str,
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    ok = ledger_service.delete_counterparty(db, ctx.organization_id, counterparty_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Контрагент не найден")
    return {"deleted": True}


@router.get("/data-sources")
def get_data_sources(
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    return {"items": ledger_service.list_data_sources(db, ctx.organization_id)}


@router.post("/data-sources/{source_id}/toggle")
def toggle_source(
    source_id: str,
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    item = ledger_service.toggle_data_source(db, ctx.organization_id, source_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Источник не найден")
    return {"item": item}


@router.get("/ledger/transactions")
def get_ledger_transactions(
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    return {
        "items": ledger_service.list_transactions_as_mock(db, ctx.organization_id),
        "accounts": ledger_service.list_accounts_as_mock(db, ctx.organization_id),
        "source": "sqlite",
    }


@router.post("/ledger/transactions")
def post_ledger_transaction(
    payload: dict,
    db: Session = Depends(get_db),
    ctx: BankContext = Depends(get_bank_context),
):
    if not payload.get("amount"):
        raise HTTPException(status_code=400, detail="Укажите сумму")
    item = ledger_service.add_manual_transaction(db, ctx.organization_id, payload)
    return {"item": item}
