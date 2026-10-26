from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataClient, CustomerDataError
from app.config import settings
from app.db.models import CalendarEvent, FeedEvent, LoanApplication, SyncState
from app.deps import BankContext
from app.domain.analytics import monthly_cash_flow
from app.domain.forecast_engine import (
    ForecastPoint,
    ForecastResult,
    PotentialEvent,
    build_forecast,
    recommend_reserve,
)
from app.domain.payment_status import derive_payment_status, payment_status_label
from app.services.sync_service import sync_organization


def _as_of(db: Session | None = None, organization_id: str | None = None) -> date:
    if db is not None and organization_id:
        state = db.get(SyncState, organization_id)
        if state and state.simulation_date:
            return date.fromisoformat(state.simulation_date)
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


_CATEGORY_SUBTITLE = {
    "SALARY": "Регулярная выплата",
    "TAX": "ЕНП (НДС и взносы)",
    "SUPPLIER": "Закупка сырья",
    "LOAN_PAYMENT": "Платеж по кредиту Альфа-Банка",
    "RENT": "Аренда помещения",
    "EQUIPMENT": "Оборудование",
}


def _event_subtitle(row: CalendarEvent) -> str:
    if row.counterparty_name:
        return row.counterparty_name
    return _CATEGORY_SUBTITLE.get(row.category, "План платежного календаря")


def _issued_liquidity_limit(db: Session, organization_id: str) -> int:
    """Доступный лимит по выданному овердрафту/линии для корректировки прогноза."""
    row = db.scalar(
        select(LoanApplication)
        .where(LoanApplication.organization_id == organization_id)
        .where(LoanApplication.status == "ISSUED")
        .where(LoanApplication.issued.is_(True))
        .order_by(LoanApplication.created_at.desc())
        .limit(1)
    )
    if row is None:
        return 0
    if row.product_code not in {"OVERDRAFT", "REVOLVING_CREDIT_LINE"}:
        return 0
    offer = json.loads(row.offer_json or "{}")
    return int(offer.get("approvedAmount") or row.amount or 0)


def _apply_liquidity_to_forecast(forecast: ForecastResult, limit: int) -> tuple[ForecastResult, bool]:
    """Сдвигает точки прогноза на величину открытого лимита.

    Если одобренный лимит чуть меньше минимума ямы (округление / доп. платежи),
    поднимаем эффективный лимит до полного закрытия — иначе демо показывает
    «разрыв ликвидирован» при остаточных −40к на графике.
    """
    if limit <= 0:
        return forecast, False
    trough = int(forecast.minimum_balance)
    effective_limit = limit
    if trough < 0 and limit + trough < 0:
        effective_limit = -trough
    points = [ForecastPoint(date=p.date, balance=int(p.balance) + effective_limit) for p in forecast.points]
    min_balance = trough + effective_limit
    min_date = forecast.minimum_balance_date
    cash_gap_amount = None
    cash_gap_date = None
    for p in points:
        if cash_gap_date is None and p.balance < 0:
            cash_gap_date = p.date
            cash_gap_amount = p.balance
    if cash_gap_amount is None:
        alarm = "READY_FOR_GROWTH" if min_balance >= forecast.recommended_reserve else "LOW_RESERVE"
        summary = (
            f"С учётом лимита {effective_limit:,} ₽ кассовый разрыв закрыт; "
            f"минимум прогноза {min_balance:,} ₽".replace(",", " ")
        )
    else:
        alarm = forecast.alarm_level
        summary = forecast.summary
    note = f"Учтён открытый лимит финансирования {effective_limit:,} ₽".replace(",", " ")
    if effective_limit > limit:
        note += f" (покрыта глубина ямы; одобрено было {limit:,} ₽)".replace(",", " ")
    updated = ForecastResult(
        alarm_level=alarm,
        horizon_days=forecast.horizon_days,
        recommended_reserve=forecast.recommended_reserve,
        minimum_balance=min_balance,
        minimum_balance_date=min_date,
        cash_gap_amount=cash_gap_amount,
        cash_gap_date=cash_gap_date,
        points=points,
        drivers=forecast.drivers,
        summary=summary,
        limitations=list(forecast.limitations) + [note],
    )
    return updated, True


def _active_application(db: Session, organization_id: str) -> dict | None:
    # Приоритет: выданная → одобренная → прочие (отказы не перекрывают успешный лимит)
    rows = list(
        db.scalars(
            select(LoanApplication)
            .where(LoanApplication.organization_id == organization_id)
            .where(LoanApplication.status.notin_(["CANCELLED"]))
            .order_by(LoanApplication.created_at.desc())
            .limit(20)
        )
    )
    if not rows:
        return None
    priority = {
        "ISSUED": 0,
        "APPROVED": 1,
        "APPROVED_WITH_CHANGES": 1,
        "MANUAL_REVIEW": 2,
        "NEED_MORE_DATA": 2,
        "SUBMITTED": 3,
        "CHECKS_IN_PROGRESS": 3,
        "DRAFT": 4,
        "REJECTED": 5,
    }
    row = sorted(rows, key=lambda r: (priority.get(r.status, 9), -r.created_at.timestamp()))[0]
    decision = json.loads(row.decision_json or "{}")
    offer = json.loads(row.offer_json or "{}")
    scoring = decision.get("scoring") if isinstance(decision, dict) else None
    return {
        "id": row.id,
        "productName": row.product_name,
        "productCode": row.product_code,
        "requestedAmount": row.amount,
        "termMonths": row.term_months,
        "termDays": row.term_days,
        "status": row.status,
        "userAction": None,
        "statusMessage": row.status,
        "scoring": scoring,
        "score": (scoring or {}).get("score") if scoring else None,
        "decision": decision or None,
        "offer": offer or None,
        "signed": row.signed,
        "issued": row.issued,
    }


def serialize_event(row: CalendarEvent, as_of: date | None = None) -> dict:
    can_split = row.category == "SUPPLIER" or row.id == "event-supplier-001" or (row.type == "EXPENSE" and row.flexibility != "FIXED")
    can_factor = (row.type == "INCOME" and row.match_status != "MATCHED") or row.id == "event-income-001"
    payload = {
        "id": row.id,
        "date": row.date,
        "type": row.type,
        "title": row.title,
        "name": row.title,
        "subtitle": _event_subtitle(row),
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
        "canSplit": can_split,
        "canFactor": can_factor,
        "isSplit": False,
        "isFactored": False,
        "isDeficitPeak": False,
        "kind": "potential",
    }
    if as_of is not None:
        status = derive_payment_status(
            match_status=row.match_status,
            event_date=row.date,
            as_of=as_of,
            kind="potential",
        )
        payload["paymentStatus"] = status
        payload["paymentStatusLabel"] = payment_status_label(status)
    return payload


def _calendar_operations(
    events: list[CalendarEvent],
    transactions: list[dict],
    accounts: list[dict],
    as_of: date,
    limit: int = 15,
) -> list[dict]:
    """Build a balanced, date-nearest register of planned and factual operations."""
    account_numbers = {
        str(account.get("accountId")): account.get("accountNumber")
        for account in accounts
        if account.get("accountId")
    }
    potentials = [
        serialize_event(event, as_of=as_of)
        for event in events
        if event.match_status not in {"MATCHED", "CANCELLED"}
    ]
    facts: list[dict] = []
    for transaction in transactions:
        booking_date = str(transaction.get("bookingDate") or transaction.get("documentDate") or "")[:10]
        if not booking_date:
            continue
        amount_payload = transaction.get("amount")
        if isinstance(amount_payload, dict):
            amount = int(amount_payload.get("value") or 0)
            currency = amount_payload.get("currency") or "RUB"
        else:
            amount = int(amount_payload or 0)
            currency = "RUB"
        direction = str(transaction.get("direction") or "DEBIT").upper()
        account_id = str(transaction.get("accountId") or "")
        counterparty = transaction.get("counterparty") or {}
        counterparty_name = transaction.get("counterpartyName") or counterparty.get("name")
        title = transaction.get("purpose") or transaction.get("title") or "Банковская операция"
        transaction_id = str(transaction.get("transactionId") or transaction.get("id") or booking_date)
        facts.append(
            {
                "id": f"bank-{transaction_id}",
                "transactionId": transaction_id,
                "date": booking_date,
                "type": "INCOME" if direction == "CREDIT" else "EXPENSE",
                "title": title,
                "name": title,
                "subtitle": counterparty_name or "Банковская выписка",
                "amount": abs(amount),
                "currency": currency,
                "category": transaction.get("category") or "OTHER",
                "source": transaction.get("source") or "BANK",
                "financialLayer": "FACT",
                "matchStatus": "FACT",
                "counterpartyName": counterparty_name,
                "accountId": account_id,
                "accountNumber": account_numbers.get(account_id),
                "direction": direction,
                "canSplit": False,
                "canFactor": False,
                "isSplit": False,
                "isFactored": False,
                "isDeficitPeak": False,
                "kind": "bank",
                "paymentStatus": "EXECUTED",
                "paymentStatusLabel": payment_status_label("EXECUTED"),
            }
        )

    def proximity(item: dict) -> tuple[int, str, str]:
        try:
            distance = abs((date.fromisoformat(str(item.get("date"))[:10]) - as_of).days)
        except ValueError:
            distance = 10**9
        return distance, str(item.get("date") or ""), str(item.get("id") or "")

    potentials.sort(key=proximity)
    facts.sort(key=proximity)
    selected = potentials[:8] + facts[:7]
    selected_ids = {item["id"] for item in selected}
    remainder = [item for item in potentials[8:] + facts[7:] if item["id"] not in selected_ids]
    if len(selected) < limit:
        selected.extend(sorted(remainder, key=proximity)[: limit - len(selected)])
    return sorted(
        selected[:limit],
        key=lambda item: (item.get("date") or "", item.get("id") or ""),
    )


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
    from app.services import ledger_service

    state = db.get(SyncState, ctx.organization_id)
    if state is None or not state.seeded or state.last_sync_at is None:
        return sync_organization(db, ctx)

    # Основной источник операций — SQLite ledger (эмуляция выписки)
    local_accounts = ledger_service.list_accounts_as_mock(db, ctx.organization_id)
    local_txns = ledger_service.list_transactions_as_mock(db, ctx.organization_id)
    if local_accounts and local_txns:
        try:
            client = CustomerDataClient()
            org = client.get_organization(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
                correlation_id=ctx.correlation_id,
            )
            obligations = client.get_credit_obligations(
                organization_id=ctx.organization_id,
                user_id=ctx.user_id,
                correlation_id=ctx.correlation_id,
            )
            stale = False
        except CustomerDataError:
            org = {
                "organizationId": ctx.organization_id,
                "fullName": "Организация",
                "inn": "",
                "industry": {"name": ""},
                "status": "UNKNOWN",
                "registrationDate": None,
            }
            obligations = []
            stale = True
        return {
            "organization": org,
            "accounts": local_accounts,
            "transactions": local_txns,
            "obligations": obligations,
            "syncedAt": state.last_sync_at,
            "stale": stale,
            "ledgerSource": "sqlite",
        }

    try:
        return _load_bank_snapshot(ctx) | {"syncedAt": state.last_sync_at, "ledgerSource": "mock"}
    except CustomerDataError:
        return {
            "organization": {
                "organizationId": ctx.organization_id,
                "fullName": "Организация",
                "inn": "",
                "industry": {"name": ""},
                "status": "UNKNOWN",
                "registrationDate": None,
            },
            "accounts": local_accounts,
            "transactions": local_txns,
            "obligations": [],
            "syncedAt": state.last_sync_at,
            "stale": True,
            "ledgerSource": "sqlite",
        }


def build_dashboard(
    db: Session,
    ctx: BankContext,
    forecast_days: int = 60,
    stress_percent: int = 0,
) -> dict:
    if forecast_days not in (30, 60, 90):
        raise ValueError("INVALID_FORECAST_DAYS")
    if stress_percent not in (0, 10, 20):
        raise ValueError("INVALID_STRESS")

    snapshot = ensure_synced(db, ctx)
    as_of = _as_of(db, ctx.organization_id)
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

    # График динамики — только локальная выписка (ledger), без подмешивания сырого ответа мока
    from app.services import ledger_service as _ledger_svc

    ledger_txns = _ledger_svc.list_transactions_as_mock(db, ctx.organization_id)
    analytics = monthly_cash_flow(ledger_txns or transactions, months=6, as_of=as_of)
    reserve_amount = total  # упрощение: текущий доступный остаток как «запас сейчас»
    recommended = recommend_reserve(analytics["averageExpense"] or 600_000)

    forecast = build_forecast(
        as_of=as_of,
        horizon_days=forecast_days,
        current_balance=total,
        events=_events_to_potential(events),
        recommended_reserve=recommended,
        stress_percent=stress_percent,
    )
    liquidity_limit = _issued_liquidity_limit(db, ctx.organization_id)
    # Сам факт выдачи лимита не является банковской транзакцией и не меняет
    # фактический или прогнозный остаток. Лимит остаётся доступным решением,
    # пока деньги реально не зачислены либо не добавлены потенциальным событием.
    overdraft_active = liquidity_limit > 0

    forecast_end = as_of + timedelta(days=forecast_days - 1)
    forecast_events = [
        event
        for event in events
        if as_of <= date.fromisoformat(event.date) <= forecast_end
        and event.match_status not in {"MATCHED", "CANCELLED"}
    ]

    potential_income = [
        event for event in forecast_events if event.type == "INCOME"
    ]
    potential_expense = [
        event for event in forecast_events if event.type == "EXPENSE"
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
        serialize_event(e, as_of=as_of)
        for e in events
        if e.date >= as_of.isoformat() and e.match_status not in {"MATCHED", "CANCELLED"}
    ]
    # Просроченные плановые платежи (дата < as_of, сверка не закрыта) — видны в реестре/радаре
    overdue = [
        serialize_event(e, as_of=as_of)
        for e in events
        if e.date < as_of.isoformat() and e.match_status not in {"MATCHED", "CANCELLED"}
    ]

    if forecast.cash_gap_date and forecast.cash_gap_amount is not None:
        upcoming.append(
            {
                "id": "peak-cash-gap",
                "date": forecast.cash_gap_date,
                "type": "EXPENSE",
                "title": "Пик кассового разрыва",
                "name": "Пик кассового разрыва",
                "subtitle": "Кассовый разрыв без кредита",
                "amount": abs(int(forecast.cash_gap_amount)),
                "currency": "RUB",
                "category": "OTHER",
                "source": "FORECAST",
                "financialLayer": "POTENTIAL_EXPENSE",
                "requirement": "MANDATORY",
                "flexibility": "FIXED",
                "matchStatus": "POTENTIAL",
                "matchedAmount": 0,
                "recurrenceTemplateId": None,
                "counterpartyName": None,
                "canSplit": False,
                "canFactor": False,
                "isSplit": False,
                "isFactored": False,
                "isDeficitPeak": True,
                "paymentStatus": "PLANNED",
                "paymentStatusLabel": payment_status_label("PLANNED"),
            }
        )

    upcoming = overdue + upcoming
    upcoming.sort(key=lambda item: (item.get("date") or "", item.get("id") or ""))
    upcoming = upcoming[:16]
    calendar_operations = _calendar_operations(events, transactions, accounts, as_of, limit=20)

    feed_rows = list(
        db.scalars(
            select(FeedEvent)
            .where(FeedEvent.organization_id == ctx.organization_id)
            .order_by(FeedEvent.created_at.desc())
            .limit(30)
        )
    )

    industry = org.get("industry") or {}
    industry_name = industry.get("name") if isinstance(industry, dict) else str(industry or "")

    now = datetime.now(timezone.utc)
    now_iso = now.isoformat().replace("+00:00", "Z")
    synced_at = snapshot.get("syncedAt")
    if isinstance(synced_at, datetime):
        synced_iso = (synced_at if synced_at.tzinfo else synced_at.replace(tzinfo=timezone.utc)).isoformat().replace("+00:00", "Z")
    else:
        synced_iso = now_iso

    freshness = "STALE" if snapshot.get("stale") else "FRESH"

    # Предпочитаем isPrimary / id=acc-4821, чтобы маска не прыгала между счетами
    from app.services.seed import DEMO_PRIMARY_ACCOUNT_ID, DEMO_PRIMARY_ACCOUNT_NUMBER

    active_accounts = [
        account
        for account in accounts
        if account.get("currency") in (None, "RUB")
        and account.get("status") in (None, "ACTIVE")
    ]
    active_accounts.sort(
        key=lambda a: (
            0 if a.get("accountId") == DEMO_PRIMARY_ACCOUNT_ID else 1,
            0 if a.get("isPrimary") else 1,
            str(a.get("accountId") or ""),
        )
    )

    account_items = []
    for idx, account in enumerate(active_accounts):
        balance = account.get("balance") or {}
        number = account.get("accountNumber") or (
            DEMO_PRIMARY_ACCOUNT_NUMBER if account.get("accountId") == DEMO_PRIMARY_ACCOUNT_ID else ""
        )
        account_items.append(
            {
                "id": account.get("accountId"),
                "name": "Основной расчетный счет" if idx == 0 else _account_name(account, idx),
                "accountNumber": number,
                "maskedNumber": _mask_account(number),
                "bankName": "АО «АЛЬФА-БАНК»",
                "balance": int(balance.get("available") or balance.get("current") or 0),
                "currency": account.get("currency") or "RUB",
                "isPrimary": idx == 0,
            }
        )

    primary_full = (
        account_items[0]["accountNumber"] if account_items else DEMO_PRIMARY_ACCOUNT_NUMBER
    )
    primary_masked = (
        account_items[0]["maskedNumber"] if account_items else _mask_account(DEMO_PRIMARY_ACCOUNT_NUMBER)
    )
    company_name = org.get("shortName") or org.get("fullName") or ""
    if company_name and not company_name.startswith("ООО"):
        # UI часто показывает юридическую форму
        company_name = org.get("fullName") or company_name

    return {
        "generatedAt": now_iso,
        "dataFreshness": {
            "status": freshness,
            "lastSyncAt": synced_iso,
        },
        "company": {
            "id": org.get("organizationId") or ctx.organization_id,
            "name": company_name,
            "inn": org.get("inn") or "",
            "kpp": org.get("kpp") or "",
            "ogrn": org.get("ogrn") or "",
            "industry": industry_name,
            "businessAgeMonths": _business_age_months(org.get("registrationDate"), as_of),
            "legalStatus": org.get("status") or "UNKNOWN",
            "ceo": "Соколов Алексей Сергеевич",
            # Полный р/с для профиля/заявки; masked — единый ярлык для радара/ленты
            "accountNumber": primary_full or DEMO_PRIMARY_ACCOUNT_NUMBER,
            "accountMasked": primary_masked,
            "bankName": "АО «АЛЬФА-БАНК»",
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
            "currentDeficitSum": forecast.minimum_balance if forecast.minimum_balance < 0 else None,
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
            "recommendedReserve": recommended,
            "stressPercent": stress_percent,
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
            "limitations": forecast.limitations,
        },
        "upcomingEvents": upcoming,
        "calendarOperations": calendar_operations,
        "cashFlowHistory": analytics["periods"],
        "analytics": analytics,
        "activeApplication": _active_application(db, ctx.organization_id),
        "overrides": {
            "isOverdraftActive": overdraft_active,
            "liquidityLimit": liquidity_limit if overdraft_active else 0,
            # P3: баннер «разрыв ликвидирован» только если прогноз реально не уходит в минус
            "gapResolved": bool(
                overdraft_active
                and forecast.minimum_balance >= 0
                and (forecast.cash_gap_amount is None or forecast.cash_gap_amount >= 0)
            ),
            "stressLevel": stress_percent,
            "horizonDays": forecast_days,
        },
        "feed": [
            {
                "id": row.id,
                "type": row.type,
                "title": row.title,
                "description": row.description,
                "createdAt": (row.created_at.replace(tzinfo=timezone.utc) if row.created_at.tzinfo is None else row.created_at).isoformat().replace("+00:00", "Z"),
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


def build_forecast_response(
    db: Session,
    ctx: BankContext,
    days: int,
    stress_percent: int = 0,
) -> dict:
    dashboard = build_dashboard(
        db, ctx, forecast_days=days, stress_percent=stress_percent
    )
    forecast = dashboard["forecast"]
    return {
        "alarmLevel": forecast["alarmLevel"],
        "horizonDays": forecast["horizonDays"],
        "recommendedReserve": dashboard["reserve"]["recommendedAmount"],
        "minimumBalance": forecast["minimumBalance"],
        "minimumBalanceDate": forecast["minimumBalanceDate"],
        "cashGapAmount": forecast.get("cashGapAmount"),
        "cashGapDate": forecast.get("cashGapDate"),
        "stressPercent": stress_percent,
        "points": forecast["points"],
        "drivers": forecast["drivers"],
        "summary": forecast["summary"],
        "limitations": forecast.get("limitations") or dashboard["limitations"],
        "balancesTotal": dashboard["balances"]["total"],
        "cashFlowSummary": dashboard["cashFlowSummary"],
    }
