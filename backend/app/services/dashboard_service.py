from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataClient, CustomerDataError
from app.config import settings
from app.db.models import CalendarEvent, FeedEvent, SyncState
from app.deps import BankContext
from app.domain.analytics import monthly_cash_flow
from app.domain.forecast_engine import (
    PotentialEvent,
    build_forecast,
    recommend_reserve,
)
from app.services.sync_service import sync_organization

NOVOSIBIRSK = timezone(timedelta(hours=7))


def _as_of() -> date:
    return date.fromisoformat(settings.as_of_date)


def _available_balance(accounts: list[dict]) -> int:
    total = 0
    for account in accounts:
        if account.get("status") not in (None, "ACTIVE"):
            continue
        if account.get("currency") not in (None, "RUB"):
            continue
        balance = account.get("balance") or {}
        available = balance.get("available")
        if available is None:
            available = balance.get("current") or 0
        total += int(available)
    return total


def _month_delta(transactions: list[dict], as_of: date) -> int:
    month = as_of.strftime("%Y-%m")
    delta = 0
    for txn in transactions:
        booking = (txn.get("bookingDate") or "")[:7]
        if booking != month:
            continue
        amount = txn.get("amount")
        value = int(amount["value"]) if isinstance(amount, dict) else int(amount or 0)
        direction = (txn.get("direction") or "").upper()
        if direction == "CREDIT":
            delta += value
        elif direction == "DEBIT":
            delta -= value
    return delta


def _mask_account(number: str | None) -> str:
    if not number or len(number) < 4:
        return "•••• ----"
    return f"•••• {number[-4:]}"


def _account_name(account: dict, index: int) -> str:
    if index == 0:
        return "Основной счет"
    return f"Счет {index + 1}"


def _business_age_months(registration_date: str | None, as_of: date) -> int | None:
    if not registration_date:
        return None
    start = date.fromisoformat(registration_date)
    return max((as_of.year - start.year) * 12 + (as_of.month - start.month), 0)


def _events_to_potential(rows: list[CalendarEvent]) -> list[PotentialEvent]:
    result: list[PotentialEvent] = []
    for row in rows:
        remaining = row.amount - (row.matched_amount or 0)
        if remaining <= 0 or row.match_status in {"MATCHED", "CANCELLED"}:
            continue
        result.append(
            PotentialEvent(
                id=row.id,
                event_date=date.fromisoformat(row.date),
                amount=row.amount,
                direction="INCOME" if row.type == "INCOME" else "EXPENSE",
                title=row.title,
                mandatory=row.requirement == "MANDATORY",
                remaining_amount=remaining,
            )
        )
    return result


def serialize_event(row: CalendarEvent) -> dict:
    return {
        "id": row.id,
        "date": row.date,
        "type": row.type,
        "title": row.title,
        "amount": row.amount,
        "currency": row.currency,
        "category": row.category,
        "source": row.source,
        "financialLayer": row.financial_layer,
        "requirement": row.requirement,
        "flexibility": row.flexibility,
        "matchStatus": row.match_status,
        "matchedAmount": row.matched_amount,
        "recurrenceTemplateId": row.recurrence_template_id,
        "counterpartyName": row.counterparty_name,
    }


def _load_bank_snapshot(ctx: BankContext) -> dict:
    client = CustomerDataClient()
    organization = client.get_organization(
        ctx.organization_id, ctx.user_id, ctx.correlation_id
    )
    accounts = client.get_accounts(
        ctx.organization_id, ctx.user_id, ctx.correlation_id
    )
    obligations = client.get_credit_obligations(
        ctx.organization_id, ctx.user_id, ctx.correlation_id
    )
    transactions: list[dict] = []
    for account in accounts:
        if account.get("currency") not in (None, "RUB"):
            continue
        if account.get("status") not in (None, "ACTIVE"):
            continue
        transactions.extend(
            client.get_transactions(account["accountId"], ctx.user_id, ctx.correlation_id)
        )
    return {
        "organization": organization,
        "accounts": accounts,
        "transactions": transactions,
        "obligations": obligations,
    }


def ensure_synced(db: Session, ctx: BankContext) -> dict:
    state = db.get(SyncState, ctx.organization_id)
    if state is None or not state.seeded or state.last_sync_at is None:
        return sync_organization(db, ctx)
    try:
        return _load_bank_snapshot(ctx) | {"syncedAt": state.last_sync_at}
    except CustomerDataError:
        # отдадим то, что можем пересчитать из локальных событий
        return {
            "organization": {
                "organizationId": ctx.organization_id,
                "fullName": "Организация",
                "inn": "",
                "industry": {"name": ""},
                "status": "UNKNOWN",
                "registrationDate": None,
            },
            "accounts": [],
            "transactions": [],
            "obligations": [],
            "syncedAt": state.last_sync_at,
            "stale": True,
        }


def build_dashboard(db: Session, ctx: BankContext, forecast_days: int = 60) -> dict:
    if forecast_days not in (30, 60, 90):
        raise ValueError("INVALID_FORECAST_DAYS")

    snapshot = ensure_synced(db, ctx)
    as_of = _as_of()
    org = snapshot["organization"]
    accounts = snapshot["accounts"]
    transactions = snapshot["transactions"]
    total = _available_balance(accounts)

    events = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == ctx.organization_id)
            .order_by(CalendarEvent.date.asc(), CalendarEvent.id.asc())
        )
    )

    analytics = monthly_cash_flow(transactions, months=6, as_of=as_of)
    reserve_amount = total  # упрощение: текущий доступный остаток как «запас сейчас»
    recommended = recommend_reserve(analytics["averageExpense"] or 600_000)

    forecast = build_forecast(
        as_of=as_of,
        horizon_days=forecast_days,
        current_balance=total,
        events=_events_to_potential(events),
        recommended_reserve=recommended,
    )

    potential_income = [
        e for e in events if e.type == "INCOME" and e.match_status not in {"MATCHED", "CANCELLED"}
    ]
    potential_expense = [
        e
        for e in events
        if e.type == "EXPENSE" and e.match_status not in {"MATCHED", "CANCELLED"}
    ]
    mandatory_expense = [e for e in potential_expense if e.requirement == "MANDATORY"]

    open_income = sum(max(e.amount - e.matched_amount, 0) for e in potential_income)
    open_expense = sum(max(e.amount - e.matched_amount, 0) for e in potential_expense)

    coverage = round(total / recommended, 1) if recommended else 0.0
    if total >= recommended:
        reserve_status = "ABOVE_RECOMMENDED"
    elif total > 0:
        reserve_status = "BELOW_RECOMMENDED"
    else:
        reserve_status = "CRITICAL"

    upcoming = [
        serialize_event(e)
        for e in events
        if e.date >= as_of.isoformat() and e.match_status not in {"MATCHED", "CANCELLED"}
    ][:10]

    feed_rows = list(
        db.scalars(
            select(FeedEvent)
            .where(FeedEvent.organization_id == ctx.organization_id)
            .order_by(FeedEvent.created_at.desc())
            .limit(5)
        )
    )

    industry = org.get("industry") or {}
    industry_name = industry.get("name") if isinstance(industry, dict) else str(industry or "")

    now = datetime.now(NOVOSIBIRSK)
    synced_at = snapshot.get("syncedAt")
    if isinstance(synced_at, datetime):
        synced_iso = synced_at.replace(tzinfo=NOVOSIBIRSK).isoformat()
    else:
        synced_iso = now.isoformat()

    freshness = "STALE" if snapshot.get("stale") else "FRESH"

    account_items = []
    for idx, account in enumerate(accounts):
        if account.get("currency") not in (None, "RUB"):
            continue
        if account.get("status") not in (None, "ACTIVE"):
            continue
        balance = account.get("balance") or {}
        account_items.append(
            {
                "id": account.get("accountId"),
                "name": _account_name(account, idx),
                "maskedNumber": _mask_account(account.get("accountNumber")),
                "balance": int(balance.get("available") or balance.get("current") or 0),
                "currency": account.get("currency") or "RUB",
            }
        )

    return {
        "generatedAt": now.isoformat(),
        "dataFreshness": {
            "status": freshness,
            "lastSyncAt": synced_iso,
        },
        "company": {
            "id": org.get("organizationId") or ctx.organization_id,
            "name": org.get("shortName") or org.get("fullName") or "",
            "inn": org.get("inn") or "",
            "industry": industry_name,
            "businessAgeMonths": _business_age_months(org.get("registrationDate"), as_of),
            "legalStatus": org.get("status") or "UNKNOWN",
        },
        "balances": {
            "total": total,
            "currency": "RUB",
            "monthDelta": _month_delta(transactions, as_of),
            "accounts": account_items,
        },
        "cashFlowSummary": {
            "potentialIncome": open_income,
            "potentialExpense": open_expense,
            "potentialIncomeCount": len(potential_income),
            "mandatoryExpenseCount": len(mandatory_expense),
        },
        "reserve": {
            "amount": reserve_amount,
            "recommendedAmount": recommended,
            "coverageMonths": coverage,
            "status": reserve_status,
        },
        "forecast": {
            "alarmLevel": forecast.alarm_level,
            "horizonDays": forecast.horizon_days,
            "minimumBalance": forecast.minimum_balance,
            "minimumBalanceDate": forecast.minimum_balance_date,
            "cashGapAmount": forecast.cash_gap_amount,
            "cashGapDate": forecast.cash_gap_date,
            "summary": forecast.summary,
            "points": [{"date": p.date, "balance": p.balance} for p in forecast.points],
            "drivers": [
                {
                    "eventId": d.event_id,
                    "date": d.date,
                    "impact": d.impact,
                    "title": d.title,
                }
                for d in forecast.drivers
            ],
        },
        "upcomingEvents": upcoming,
        "cashFlowHistory": analytics["periods"],
        "activeApplication": None,
        "feed": [
            {
                "id": row.id,
                "type": row.type,
                "title": row.title,
                "description": row.description,
                "createdAt": row.created_at.replace(tzinfo=NOVOSIBIRSK).isoformat()
                if row.created_at.tzinfo is None
                else row.created_at.isoformat(),
                "requiresAction": row.requires_action,
                "target": {
                    "type": row.target_type,
                    "id": row.target_id,
                }
                if row.target_type
                else None,
            }
            for row in feed_rows
        ],
        "limitations": forecast.limitations,
    }


def build_forecast_response(db: Session, ctx: BankContext, days: int) -> dict:
    dashboard = build_dashboard(db, ctx, forecast_days=days)
    forecast = dashboard["forecast"]
    return {
        "alarmLevel": forecast["alarmLevel"],
        "horizonDays": forecast["horizonDays"],
        "recommendedReserve": dashboard["reserve"]["recommendedAmount"],
        "minimumBalance": forecast["minimumBalance"],
        "minimumBalanceDate": forecast["minimumBalanceDate"],
        "cashGapAmount": forecast.get("cashGapAmount"),
        "cashGapDate": forecast.get("cashGapDate"),
        "points": forecast["points"],
        "drivers": forecast["drivers"],
        "summary": forecast["summary"],
        "limitations": dashboard["limitations"],
    }
