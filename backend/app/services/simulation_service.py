from __future__ import annotations

import json
from uuid import uuid4
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.db.models import BankAccount, CalendarEvent, EventMatch, FeedEvent, FinancingSimulation, LedgerTransaction, SyncState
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

RISK_SCENARIO_SOURCE = "RISK_SCENARIO"
RISK_LEVELS = {
    "critical": "CRITICAL_DEFICIT",
    "dependent": "INFLOW_DEPENDENT",
    "low_reserve": "LOW_RESERVE",
    "growth": "READY_FOR_GROWTH",
}


def list_scenarios() -> dict:
    return {"items": [{"id": key, **value} for key, value in SCENARIOS.items()]}


def create_simulation(db: Session, ctx: BankContext, payload: dict) -> dict:
    product_code = str(payload.get("productCode") or "OVERDRAFT")
    product_name = str(payload.get("productName") or product_code)
    amount = int(payload.get("amount") or 0)
    term_months = int(payload.get("termMonths") or 1)
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Сумма финансирования должна быть положительной")
    row = FinancingSimulation(
        id=f"fin-sim-{uuid4().hex[:10]}", organization_id=ctx.organization_id,
        product_code=product_code, product_name=product_name, amount=amount,
        term_months=term_months, quote_id=payload.get("quoteId"),
        option_id=payload.get("optionId"), payload_json=json.dumps(payload, ensure_ascii=False),
    )
    db.add(row)
    db.commit()
    return {
        "simulationId": row.id,
        "productCode": row.product_code,
        "productName": row.product_name,
        "amount": row.amount,
        "termMonths": row.term_months,
        "quoteId": row.quote_id,
    }


def get_clock(db: Session | None = None, ctx: BankContext | None = None) -> dict:
    if db is not None and ctx is not None:
        state = db.get(SyncState, ctx.organization_id)
        if state and state.simulation_date:
            return {"currentDate": state.simulation_date}
    return {"currentDate": settings.as_of_date}


def set_clock(value: str, db: Session | None = None, ctx: BankContext | None = None) -> dict:
    try:
        selected = date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Некорректная дата симуляции") from exc
    if db is not None and ctx is not None:
        state = db.get(SyncState, ctx.organization_id)
        if state is None:
            state = SyncState(organization_id=ctx.organization_id, seeded=False)
            db.add(state)
        previous = state.simulation_date or settings.as_of_date
        state.simulation_date = selected.isoformat()
        db.commit()
        return {"previousDate": previous, "currentDate": state.simulation_date}
    previous = settings.as_of_date
    settings.as_of_date = selected.isoformat()
    return {"previousDate": previous, "currentDate": settings.as_of_date}


def _clear_risk_scenario(db: Session, organization_id: str) -> dict:
    transactions = list(db.scalars(
        select(LedgerTransaction)
        .where(LedgerTransaction.organization_id == organization_id)
        .where(LedgerTransaction.source == RISK_SCENARIO_SOURCE)
    ))
    for transaction in transactions:
        account = db.get(BankAccount, transaction.account_id)
        if account is not None:
            delta = transaction.amount if transaction.direction == "CREDIT" else -transaction.amount
            account.balance_available -= delta
            account.balance_current -= delta
        db.delete(transaction)
    events = list(db.scalars(
        select(CalendarEvent)
        .where(CalendarEvent.organization_id == organization_id)
        .where(CalendarEvent.source == RISK_SCENARIO_SOURCE)
    ))
    for event in events:
        db.delete(event)
    db.commit()
    return {"transactions": len(transactions), "events": len(events)}


def apply_risk_scenario(db: Session, ctx: BankContext, level: str) -> dict:
    from app.services.dashboard_service import build_dashboard

    normalized = level.lower().strip()
    cleared = _clear_risk_scenario(db, ctx.organization_id)
    if normalized == "normal":
        dashboard = build_dashboard(db, ctx, forecast_days=60, stress_percent=0)
        return {"scenario": "normal", "cleared": cleared, "forecast": dashboard["forecast"]}
    if normalized not in RISK_LEVELS:
        raise HTTPException(status_code=400, detail="Неизвестный уровень тревоги")

    baseline = build_dashboard(db, ctx, forecast_days=60, stress_percent=0)
    state = db.get(SyncState, ctx.organization_id)
    as_of = date.fromisoformat(state.simulation_date if state and state.simulation_date else settings.as_of_date)
    event_date = (as_of + timedelta(days=7)).isoformat()
    balance = int(baseline["balances"]["total"])
    reserve = int(baseline["reserve"]["recommendedAmount"])
    mandatory_expense = sum(
        max(event.amount - (event.matched_amount or 0), 0)
        for event in db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == ctx.organization_id)
            .where(CalendarEvent.type == "EXPENSE")
            .where(CalendarEvent.requirement == "MANDATORY")
            .where(CalendarEvent.match_status.notin_(["MATCHED", "CANCELLED"]))
            .where(CalendarEvent.date >= as_of.isoformat())
            .where(CalendarEvent.date <= (as_of + timedelta(days=59)).isoformat())
        )
    )

    if normalized in {"critical", "dependent"}:
        event_type = "EXPENSE" if normalized == "critical" else "INCOME"
        amount = 10_000_000
        db.add(CalendarEvent(
            id=f"risk-scenario-{normalized}", organization_id=ctx.organization_id,
            date=event_date if normalized == "critical" else as_of.isoformat(),
            type=event_type,
            title="Демо: критический обязательный платёж" if normalized == "critical" else "Демо: ожидаемое поступление для покрытия выплат",
            amount=amount, currency="RUB", category="OTHER", source=RISK_SCENARIO_SOURCE,
            financial_layer="POTENTIAL_EXPENSE" if event_type == "EXPENSE" else "POTENTIAL_INCOME",
            requirement="MANDATORY" if event_type == "EXPENSE" else "PLANNED",
            flexibility="FIXED", match_status="POTENTIAL", matched_amount=0,
            counterparty_name="Демонстрационный сценарий",
        ))
    else:
        target_balance = mandatory_expense + (reserve // 2 if normalized == "low_reserve" else reserve + 100_000)
        delta = target_balance - balance
        if delta:
            account = db.scalar(
                select(BankAccount)
                .where(BankAccount.organization_id == ctx.organization_id)
                .where(BankAccount.is_primary.is_(True))
                .limit(1)
            )
            if account is None:
                raise HTTPException(status_code=409, detail="Основной счёт для сценария не найден")
            direction = "CREDIT" if delta > 0 else "DEBIT"
            amount = abs(delta)
            account.balance_available += delta
            account.balance_current += delta
            db.add(LedgerTransaction(
                id=f"risk-scenario-bank-{normalized}", organization_id=ctx.organization_id,
                account_id=account.id, booking_date=as_of.isoformat(), direction=direction,
                amount=amount, currency="RUB",
                title="Демо: фактическое пополнение" if delta > 0 else "Демо: корректировка остатка",
                counterparty_name="Демонстрационный сценарий", category="OTHER",
                source=RISK_SCENARIO_SOURCE,
            ))
    db.commit()
    dashboard = build_dashboard(db, ctx, forecast_days=60, stress_percent=0)
    return {
        "scenario": normalized,
        "expectedAlarmLevel": RISK_LEVELS[normalized],
        "actualAlarmLevel": dashboard["forecast"]["alarmLevel"],
        "forecast": dashboard["forecast"],
        "cleared": cleared,
    }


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
    event = None
    if payload.get("createPotential", True):
        event = CalendarEvent(
            id=f"simulation-event-{suffix}",
            organization_id=ctx.organization_id,
            date=payload["potentialDate"],
            type=spec["type"],
            title=full_title,
            amount=amount,
            currency="RUB",
            category=spec["category"],
            source="SIMULATION_USER",
            financial_layer="POTENTIAL_INCOME" if spec["type"] == "INCOME" else "POTENTIAL_EXPENSE",
            requirement="MANDATORY" if spec["type"] == "EXPENSE" else "PLANNED",
            flexibility="FIXED" if scenario_id in {"loan", "tax", "salary"} else "MOVABLE",
            match_status="POTENTIAL",
            matched_amount=0,
            counterparty_name=counterparty,
        )
    primary_acc = db.scalar(
        select(BankAccount)
        .where(BankAccount.organization_id == ctx.organization_id)
        .where(BankAccount.is_primary.is_(True))
        .limit(1)
    )
    account_id = primary_acc.id if primary_acc is not None else "acc-4821"
    transaction = LedgerTransaction(
        id=f"simulation-bank-{suffix}",
        organization_id=ctx.organization_id,
        account_id=account_id,
        booking_date=payload["bankDate"],
        direction=spec["direction"],
        amount=amount,
        currency="RUB",
        title=full_title,
        counterparty_name=counterparty,
        category=spec["category"],
        source="BANK_SIMULATION",
    )
    if event is not None:
        db.add(event)
    db.add(transaction)
    db.commit()

    candidate = None
    matched_event = event
    events = [event] if event is not None else list(db.scalars(
        select(CalendarEvent)
        .where(CalendarEvent.organization_id == ctx.organization_id)
        .where(CalendarEvent.match_status.in_(["POTENTIAL", "PARTIALLY_MATCHED"]))
    ))
    for possible_event in events:
        items = event_service.list_match_candidates(db, ctx, possible_event.id)["items"]
        possible = next((item for item in items if item["transactionId"] == transaction.id), None)
        if possible and (candidate is None or possible["score"] > candidate["score"]):
            candidate = possible
            matched_event = possible_event
    matched = False
    match_result = None
    if payload.get("autoMatch") and candidate and candidate["recommended"] and matched_event:
        match_result = event_service.match_event(
            db, ctx, matched_event.id, {"transactionId": transaction.id}
        )
        matched = True

    return {
        "scenario": scenario_id,
        "potential": event_service.serialize_event(matched_event) if matched_event else None,
        "transaction": event_service._serialize_transaction(transaction),
        "candidate": candidate,
        "autoMatched": matched,
        "match": match_result,
    }


def clear_temporary_data(db: Session) -> dict:
    transactions = list(db.scalars(
        select(LedgerTransaction).where(
            LedgerTransaction.source.in_(["BANK_SIMULATION", RISK_SCENARIO_SOURCE])
        )
    ))
    transaction_ids = {row.id for row in transactions}
    events = list(db.scalars(
        select(CalendarEvent).where(or_(
            CalendarEvent.source == "SIMULATION_USER",
            CalendarEvent.source == RISK_SCENARIO_SOURCE,
            CalendarEvent.id.like("simulation-event-%"),
        ))
    ))
    event_ids = {row.id for row in events}

    matches = list(db.scalars(select(EventMatch)))
    removed_matches = 0
    for match in matches:
        if match.transaction_id not in transaction_ids and match.event_id not in event_ids:
            continue
        linked_event = db.get(CalendarEvent, match.event_id)
        if linked_event is not None and linked_event.id not in event_ids:
            linked_event.matched_amount = max(0, linked_event.matched_amount - match.matched_amount)
            linked_event.match_status = "POTENTIAL" if linked_event.matched_amount == 0 else "PARTIALLY_MATCHED"
        db.delete(match)
        removed_matches += 1

    for feed in list(db.scalars(select(FeedEvent))):
        if feed.target_id in event_ids:
            db.delete(feed)
    for row in transactions:
        if row.source == RISK_SCENARIO_SOURCE:
            account = db.get(BankAccount, row.account_id)
            if account is not None:
                delta = row.amount if row.direction == "CREDIT" else -row.amount
                account.balance_available -= delta
                account.balance_current -= delta
        db.delete(row)
    for row in events:
        db.delete(row)
    db.commit()
    return {"transactions": len(transactions), "events": len(events), "matches": removed_matches}
