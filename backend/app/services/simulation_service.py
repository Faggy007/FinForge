from __future__ import annotations

from uuid import uuid4
from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, LedgerTransaction
from app.deps import BankContext
from app.services import event_service
from app.config import settings


SCENARIOS = {
    "contract": {
        "name": "Оплата по договору",
        "type": "INCOME",
        "direction": "CREDIT",
        "category": "REVENUE",
        "amount": 1_200_000,
        "title": "Оплата по договору поставки",
        "counterpartyName": "ООО ДомПроект",
        "reference": "Договор №128",
        "bindingFields": ["Номер договора", "Контрагент", "Сумма", "Дата"],
    },
    "loan": {
        "name": "Платёж по кредиту",
        "type": "EXPENSE",
        "direction": "DEBIT",
        "category": "LOAN_PAYMENT",
        "amount": 40_000,
        "title": "Ежемесячный платёж по кредиту",
        "counterpartyName": "АО Альфа-Банк",
        "reference": "Кредитный договор №КР-2025-041",
        "bindingFields": ["Номер кредитного договора", "Банк", "Сумма", "Дата"],
    },
    "tax": {
        "name": "Налоговый платёж",
        "type": "EXPENSE",
        "direction": "DEBIT",
        "category": "TAX",
        "amount": 280_000,
        "title": "Единый налоговый платёж",
        "counterpartyName": "ФНС России",
        "reference": "ЕНП за октябрь 2026",
        "bindingFields": ["Налоговый период", "Получатель", "Сумма", "Дата"],
    },
    "salary": {
        "name": "Заработная плата",
        "type": "EXPENSE",
        "direction": "DEBIT",
        "category": "SALARY",
        "amount": 420_000,
        "title": "Выплата заработной платы",
        "counterpartyName": "Сотрудники организации",
        "reference": "Зарплатный реестр №ЗП-1026",
        "bindingFields": ["Номер реестра", "Получатель", "Сумма", "Дата"],
    },
}


def list_scenarios() -> dict:
    return {"items": [{"id": key, **value} for key, value in SCENARIOS.items()]}


def get_clock() -> dict:
    return {"currentDate": settings.as_of_date}


def set_clock(value: str) -> dict:
    try:
        selected = date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Некорректная дата симуляции") from exc
    previous = settings.as_of_date
    settings.as_of_date = selected.isoformat()
    return {"previousDate": previous, "currentDate": settings.as_of_date}


def run_scenario(db: Session, ctx: BankContext, payload: dict) -> dict:
    scenario_id = payload["scenario"]
    spec = SCENARIOS.get(scenario_id)
    if spec is None:
        raise HTTPException(status_code=404, detail="Сценарий симуляции не найден")

    amount = payload["amount"]
    title = payload["title"].strip()
    counterparty = payload["counterpartyName"].strip()
    reference = payload["reference"].strip()
    full_title = " · ".join(part for part in (title, reference) if part)
    suffix = uuid4().hex[:10]
    event = CalendarEvent(
        id=f"simulation-event-{suffix}",
        organization_id=ctx.organization_id,
        date=payload["potentialDate"],
        type=spec["type"],
        title=full_title,
        amount=amount,
        currency="RUB",
        category=spec["category"],
        source="USER",
        financial_layer="POTENTIAL_INCOME" if spec["type"] == "INCOME" else "POTENTIAL_EXPENSE",
        requirement="MANDATORY" if spec["type"] == "EXPENSE" else "PLANNED",
        flexibility="FIXED" if scenario_id in {"loan", "tax", "salary"} else "MOVABLE",
        match_status="POTENTIAL",
        matched_amount=0,
        counterparty_name=counterparty,
    )
    transaction = LedgerTransaction(
        id=f"simulation-bank-{suffix}",
        organization_id=ctx.organization_id,
        account_id="acc-4821",
        booking_date=payload["bankDate"],
        direction=spec["direction"],
        amount=amount,
        currency="RUB",
        title=full_title,
        counterparty_name=counterparty,
        category=spec["category"],
        source="BANK_SIMULATION",
    )
    db.add_all([event, transaction])
    db.commit()

    candidates = event_service.list_match_candidates(db, ctx, event.id)["items"]
    candidate = next((item for item in candidates if item["transactionId"] == transaction.id), None)
    matched = False
    match_result = None
    if payload.get("autoMatch") and candidate and candidate["recommended"]:
        match_result = event_service.match_event(
            db, ctx, event.id, {"transactionId": transaction.id}
        )
        matched = True

    return {
        "scenario": scenario_id,
        "potential": event_service.serialize_event(event),
        "transaction": event_service._serialize_transaction(transaction),
        "candidate": candidate,
        "autoMatched": matched,
        "match": match_result,
    }
