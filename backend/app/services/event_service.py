from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import re
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, EventMatch, FeedEvent, LedgerTransaction
from app.deps import BankContext
from app.services.dashboard_service import build_forecast_response, serialize_event


def list_events(db: Session, ctx: BankContext, date_from: str | None, date_to: str | None) -> dict:
    stmt = (
        select(CalendarEvent)
        .where(CalendarEvent.organization_id == ctx.organization_id)
        .order_by(CalendarEvent.date.asc(), CalendarEvent.id.asc())
    )
    rows = list(db.scalars(stmt))
    items = []
    for row in rows:
        if date_from and row.date < date_from:
            continue
        if date_to and row.date > date_to:
            continue
        items.append(serialize_event(row))
    return {"items": items}


def create_event(db: Session, ctx: BankContext, payload: dict) -> dict:
    event_type = payload.get("type")
    amount = int(payload.get("amount") or 0)
    event_date = payload.get("date")
    title = (payload.get("title") or "").strip()

    if event_type not in {"INCOME", "EXPENSE"}:
        raise HTTPException(status_code=400, detail=_err("INVALID_TYPE", "Тип должен быть INCOME или EXPENSE", ctx))
    if amount <= 0:
        raise HTTPException(status_code=400, detail=_err("INVALID_AMOUNT", "Сумма должна быть больше нуля", ctx))
    if not event_date or not title:
        raise HTTPException(status_code=400, detail=_err("INVALID_PAYLOAD", "Нужны date и title", ctx))

    flexibility = payload.get("flexibility") or "MOVABLE"
    requirement = payload.get("requirement")
    if requirement is None:
        requirement = "MANDATORY" if flexibility in {"FIXED", "MANDATORY"} else "PLANNED"
    if flexibility == "MANDATORY":
        # во входной форме flexibility иногда путают с requirement
        requirement = "MANDATORY"
        flexibility = "FIXED"

    event = CalendarEvent(
        id=f"event-user-{uuid4().hex[:8]}",
        organization_id=ctx.organization_id,
        date=event_date,
        type=event_type,
        title=title,
        amount=amount,
        currency=payload.get("currency") or "RUB",
        category=payload.get("category") or "OTHER",
        source="USER",
        financial_layer="POTENTIAL_INCOME" if event_type == "INCOME" else "POTENTIAL_EXPENSE",
        requirement=requirement,
        flexibility=flexibility,
        match_status="POTENTIAL",
        matched_amount=0,
        counterparty_name=payload.get("counterpartyName"),
    )
    db.add(event)
    db.add(
        FeedEvent(
            id=f"feed-{uuid4().hex[:10]}",
            organization_id=ctx.organization_id,
            type="CALENDAR_EVENT_ADDED",
            title="Добавлено событие в календарь",
            description=f"{title}: {amount:,} ₽".replace(",", " "),
            requires_action=False,
            target_type="CASH_FLOW_EVENT",
            target_id=event.id,
        )
    )
    db.commit()
    db.refresh(event)

    forecast = build_forecast_response(db, ctx, days=60)
    return {"event": serialize_event(event), "forecast": _forecast_compact(forecast)}


def patch_event(db: Session, ctx: BankContext, event_id: str, payload: dict) -> dict:
    event = db.get(CalendarEvent, event_id)
    if event is None or event.organization_id != ctx.organization_id:
        raise HTTPException(status_code=404, detail=_err("EVENT_NOT_FOUND", "Событие не найдено", ctx))
    if "date" in payload and payload["date"]:
        event.date = payload["date"]
    if "amount" in payload and payload["amount"] is not None:
        amount = int(payload["amount"])
        if amount <= 0:
            raise HTTPException(status_code=400, detail=_err("INVALID_AMOUNT", "Сумма должна быть больше нуля", ctx))
        event.amount = amount
    if "title" in payload and payload["title"]:
        event.title = payload["title"]
    if "flexibility" in payload and payload["flexibility"]:
        event.flexibility = payload["flexibility"]
    if "requirement" in payload and payload["requirement"]:
        event.requirement = payload["requirement"]
    if "category" in payload and payload["category"]:
        event.category = payload["category"]
    if "counterpartyName" in payload:
        event.counterparty_name = (payload["counterpartyName"] or "").strip() or None

    db.add(
        FeedEvent(
            id=f"feed-{uuid4().hex[:10]}",
            organization_id=ctx.organization_id,
            type="FORECAST_UPDATED",
            title="Прогноз обновлен",
            description=f"Изменено событие «{event.title}»",
            requires_action=False,
            target_type="FORECAST",
            target_id="forecast-current",
        )
    )
    db.commit()
    db.refresh(event)
    forecast = build_forecast_response(db, ctx, days=60)
    return {"event": serialize_event(event), "forecast": _forecast_compact(forecast)}


def match_event(db: Session, ctx: BankContext, event_id: str, payload: dict) -> dict:
    event = db.get(CalendarEvent, event_id)
    if event is None or event.organization_id != ctx.organization_id:
        raise HTTPException(status_code=404, detail=_err("EVENT_NOT_FOUND", "Событие не найдено", ctx))

    transaction_ids = payload.get("transactionIds") or []
    if payload.get("transactionId"):
        transaction_ids = [payload["transactionId"]]
    transaction_ids = list(dict.fromkeys(transaction_ids))
    if not transaction_ids:
        raise HTTPException(status_code=400, detail=_err("INVALID_MATCH", "Выберите банковскую операцию", ctx))
    if event.match_status in {"MATCHED", "CANCELLED"}:
        raise HTTPException(status_code=409, detail=_err("EVENT_ALREADY_CLOSED", "Потенциальная операция уже закрыта", ctx))

    expected_direction = "CREDIT" if event.type == "INCOME" else "DEBIT"
    requested_amount = int(payload.get("matchedAmount") or 0)
    remaining = max(0, event.amount - event.matched_amount)
    allocated = 0
    matched_transactions: list[dict] = []
    for txn_id in transaction_ids:
        transaction = db.get(LedgerTransaction, txn_id)
        if transaction is None or transaction.organization_id != ctx.organization_id:
            raise HTTPException(status_code=404, detail=_err("TRANSACTION_NOT_FOUND", "Банковская операция не найдена", ctx))
        if transaction.direction != expected_direction:
            raise HTTPException(status_code=400, detail=_err("DIRECTION_MISMATCH", "Направление банковской операции не совпадает с потенциалом", ctx))
        occupied = db.scalar(select(EventMatch).where(EventMatch.transaction_id == txn_id).limit(1))
        if occupied is not None:
            raise HTTPException(status_code=409, detail=_err("TRANSACTION_ALREADY_MATCHED", "Банковская операция уже связана с потенциалом", ctx))

        available = max(0, remaining - allocated)
        match_amount = min(transaction.amount, available)
        if requested_amount > 0 and len(transaction_ids) == 1:
            match_amount = min(match_amount, requested_amount)
        if match_amount <= 0:
            break
        db.add(EventMatch(
            id=f"match-{uuid4().hex[:10]}",
            event_id=event.id,
            transaction_id=txn_id,
            matched_amount=match_amount,
        ))
        allocated += match_amount
        matched_transactions.append(_serialize_transaction(transaction))

    if allocated <= 0:
        raise HTTPException(status_code=400, detail=_err("INVALID_MATCH", "Нет суммы для сопоставления", ctx))

    event.matched_amount = min(event.amount, event.matched_amount + allocated)
    if event.matched_amount >= event.amount:
        event.match_status = "MATCHED"
    else:
        event.match_status = "PARTIALLY_MATCHED"

    db.add(FeedEvent(
        id=f"feed-{uuid4().hex[:10]}",
        organization_id=ctx.organization_id,
        type="CASH_FLOW_EVENT_MATCHED",
        title="Потенциальная операция сверена",
        description=f"«{event.title}» связано с банковской операцией на {allocated:,} ₽".replace(",", " "),
        requires_action=False,
        target_type="CASH_FLOW_EVENT",
        target_id=event.id,
    ))
    db.commit()
    db.refresh(event)
    forecast = build_forecast_response(db, ctx, days=60)
    return {
        "event": serialize_event(event),
        "matchedTransactions": matched_transactions,
        "forecast": _forecast_compact(forecast),
    }


def list_match_candidates(db: Session, ctx: BankContext, event_id: str) -> dict:
    event = db.get(CalendarEvent, event_id)
    if event is None or event.organization_id != ctx.organization_id:
        raise HTTPException(status_code=404, detail=_err("EVENT_NOT_FOUND", "Событие не найдено", ctx))

    expected_direction = "CREDIT" if event.type == "INCOME" else "DEBIT"
    occupied_ids = set(db.scalars(
        select(EventMatch.transaction_id)
        .join(CalendarEvent, EventMatch.event_id == CalendarEvent.id)
        .where(CalendarEvent.organization_id == ctx.organization_id)
    ))
    event_date = date.fromisoformat(event.date)
    min_date = (event_date - timedelta(days=90)).isoformat()
    max_date = (event_date + timedelta(days=90)).isoformat()
    event_tokens = _tokens(f"{event.title} {event.counterparty_name or ''}")
    remaining = max(1, event.amount - event.matched_amount)
    rows = list(db.scalars(
        select(LedgerTransaction)
        .where(LedgerTransaction.organization_id == ctx.organization_id)
        .where(LedgerTransaction.direction == expected_direction)
        .where(LedgerTransaction.booking_date >= min_date)
        .where(LedgerTransaction.booking_date <= max_date)
    ))
    candidates = []
    for row in rows:
        if row.id in occupied_ids:
            continue
        day_delta = abs((date.fromisoformat(row.booking_date) - event_date).days)
        if day_delta > 90:
            continue
        amount_delta = abs(row.amount - remaining)
        amount_ratio = amount_delta / max(row.amount, remaining)
        overlap = event_tokens & _tokens(f"{row.title} {row.counterparty_name or ''}")
        same_counterparty = bool(
            event.counterparty_name and row.counterparty_name
            and event.counterparty_name.casefold() == row.counterparty_name.casefold()
        )
        score = max(0, 55 - round(amount_ratio * 55)) + max(0, 25 - day_delta // 3)
        score += 20 if same_counterparty else min(20, len(overlap) * 7)
        reasons = []
        if amount_ratio <= 0.1:
            reasons.append("сумма почти совпадает")
        elif row.amount >= remaining:
            reasons.append("сумма покрывает потенциал")
        if day_delta <= 7:
            reasons.append("близкая дата")
        if same_counterparty:
            reasons.append("совпадает контрагент")
        elif overlap:
            reasons.append("похоже назначение")
        candidates.append({
            **_serialize_transaction(row),
            "score": min(100, score),
            "recommended": score >= 65,
            "reasons": reasons or ["подходит по направлению операции"],
        })
    candidates.sort(key=lambda item: (-item["score"], abs(item["amount"] - remaining), item["bookingDate"]))
    return {"event": serialize_event(event), "items": candidates[:12]}


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-zа-яё0-9]+", value.casefold()) if len(token) >= 3}


def _serialize_transaction(row: LedgerTransaction) -> dict:
    return {
        "transactionId": row.id,
        "bookingDate": row.booking_date,
        "direction": row.direction,
        "amount": row.amount,
        "currency": row.currency,
        "title": row.title,
        "counterpartyName": row.counterparty_name,
        "category": row.category,
        "source": row.source,
    }


def confirm_event(db: Session, ctx: BankContext, event_id: str) -> dict:
    """Подтверждение потенциального события без привязки к операции."""
    event = db.get(CalendarEvent, event_id)
    if event is None or event.organization_id != ctx.organization_id:
        raise HTTPException(status_code=404, detail=_err("EVENT_NOT_FOUND", "Событие не найдено", ctx))
    if event.match_status == "CANCELLED":
        raise HTTPException(status_code=400, detail=_err("EVENT_CANCELLED", "Событие отменено", ctx))

    # подтверждение плана: оставляем в потенциальном слое, фиксируем requirement
    if event.type == "EXPENSE" and event.requirement != "MANDATORY":
        event.requirement = "MANDATORY"
    db.commit()
    db.refresh(event)
    forecast = build_forecast_response(db, ctx, days=60)
    return {"event": serialize_event(event), "forecast": _forecast_compact(forecast)}


def _forecast_compact(forecast: dict) -> dict:
    return {
        "alarmLevel": forecast["alarmLevel"],
        "minimumBalance": forecast["minimumBalance"],
        "minimumBalanceDate": forecast["minimumBalanceDate"],
        "cashGapAmount": forecast.get("cashGapAmount"),
        "cashGapDate": forecast.get("cashGapDate"),
        "summary": forecast.get("summary"),
        "recalculatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "planImpact": {
            "minimumBalance": forecast["minimumBalance"],
            "minimumBalanceDate": forecast["minimumBalanceDate"],
        },
    }


def _err(code: str, message: str, ctx: BankContext) -> dict:
    return {
        "code": code,
        "message": message,
        "details": [],
        "correlationId": ctx.correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
