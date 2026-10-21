from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, EventMatch, FeedEvent
from app.deps import BankContext
from app.services.dashboard_service import build_forecast_response, serialize_event

NOVOSIBIRSK = timezone(timedelta(hours=7))

BANK_LOCKED_SOURCES = {"BANK_LOAN_SCHEDULE"}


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
    if event.source in BANK_LOCKED_SOURCES:
        raise HTTPException(
            status_code=403,
            detail=_err("EVENT_LOCKED", "Банковский график нельзя изменять", ctx),
        )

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
    matched_amount = int(payload.get("matchedAmount") or 0)
    if not transaction_ids or matched_amount <= 0:
        raise HTTPException(status_code=400, detail=_err("INVALID_MATCH", "Нужны transactionIds и matchedAmount", ctx))

    for txn_id in transaction_ids:
        db.add(
            EventMatch(
                id=f"match-{uuid4().hex[:10]}",
                event_id=event.id,
                transaction_id=txn_id,
                matched_amount=matched_amount if len(transaction_ids) == 1 else matched_amount,
            )
        )

    event.matched_amount = min(event.amount, event.matched_amount + matched_amount)
    if event.matched_amount >= event.amount:
        event.match_status = "MATCHED"
    else:
        event.match_status = "PARTIALLY_MATCHED"

    db.commit()
    db.refresh(event)
    forecast = build_forecast_response(db, ctx, days=60)
    return {"event": serialize_event(event), "forecast": _forecast_compact(forecast)}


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
        "recalculatedAt": datetime.now(NOVOSIBIRSK).isoformat(),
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
        "timestamp": datetime.now(NOVOSIBIRSK).isoformat(),
    }
