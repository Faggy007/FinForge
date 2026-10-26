from __future__ import annotations

from datetime import date, datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataClient, CustomerDataError
from app.config import settings
from app.db.models import CalendarEvent, SyncState
from app.deps import BankContext
from app.services import ledger_service
from app.services.seed import seed_cash_gap_calendar, upsert_loan_schedule_events



def sync_organization(db: Session, ctx: BankContext) -> dict:
    client = CustomerDataClient()
    organization: dict = {"organizationId": ctx.organization_id}
    accounts: list[dict] = []
    obligations: list[dict] = []
    transactions: list[dict] = []
    sync_errors: list[str] = []
    as_of = date.fromisoformat(settings.as_of_date)
    date_from = (as_of - timedelta(days=365)).isoformat()
    date_to = as_of.isoformat()

    try:
        organization = client.get_organization(
            ctx.organization_id, ctx.user_id, ctx.correlation_id
        )
    except CustomerDataError as exc:
        sync_errors.append(f"organization: {exc}")
    try:
        accounts = client.get_accounts(
            ctx.organization_id, ctx.user_id, ctx.correlation_id
        )
    except CustomerDataError as exc:
        sync_errors.append(f"accounts: {exc}")
    try:
        obligations = client.get_credit_obligations(
            ctx.organization_id, ctx.user_id, ctx.correlation_id
        )
    except CustomerDataError as exc:
        sync_errors.append(f"obligations: {exc}")

    for account in accounts:
        if account.get("status") and account["status"] != "ACTIVE":
            continue
        if account.get("currency") and account["currency"] != "RUB":
            continue
        account_id = account["accountId"]
        try:
            transactions.extend(
                client.get_transactions(
                    account_id,
                    ctx.user_id,
                    ctx.correlation_id,
                    date_from=date_from,
                    date_to=date_to,
                )
            )
        except CustomerDataError as exc:
            sync_errors.append(f"transactions/{account_id}: {exc}")

    # --- SQLite ledger: счета и фактические операции ---
    if accounts:
        ledger_service.upsert_accounts_from_mock(db, ctx.organization_id, accounts)
        # Мок не знает про локальную выдачу — возвращаем CREDIT BANK_PRODUCT на баланс
        ledger_service.apply_local_product_credits(db, ctx.organization_id)
    if transactions:
        ledger_service.upsert_transactions_from_mock(db, ctx.organization_id, transactions)
        ledger_service.upsert_counterparties_from_transactions(
            db, ctx.organization_id, transactions
        )
    if sync_errors and not transactions:
        ledger_service.seed_synthetic_ledger(db, ctx.organization_id)
    ledger_service.seed_counterparties(db, ctx.organization_id)

    state = db.get(SyncState, ctx.organization_id)
    if state is None:
        state = SyncState(organization_id=ctx.organization_id, seeded=False)
        db.add(state)

    # График кредитов из мока только до демо-сида: иначе ломает эталонный gap −860к
    # и после выдачи овердрафта удваивает долговую нагрузку в календаре.
    if not state.seeded:
        upsert_loan_schedule_events(db, ctx.organization_id, obligations)

    if not state.seeded:
        existing = db.scalar(
            select(CalendarEvent.id)
            .where(CalendarEvent.organization_id == ctx.organization_id)
            .limit(1)
        )
        if existing is None:
            seed_cash_gap_calendar(db, ctx.organization_id)
        # Паттерны из выписки — только до демо-сида; иначе раздувают эталонный gap
        ledger_service.rebuild_recurring_calendar_events(
            db,
            ctx.organization_id,
            as_of=as_of,
            months_ahead=3,
        )
        state.seeded = True

    local_accounts = ledger_service.list_accounts_as_mock(db, ctx.organization_id)
    ledger_service.seed_data_sources(db, ctx.organization_id, accounts_count=len(local_accounts))

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    state.last_sync_at = now
    db.commit()

    # Ответ дашборду: предпочитаем локальный ledger (после кредитов выдачи)
    local_txns = ledger_service.list_transactions_as_mock(db, ctx.organization_id)
    return {
        "organization": organization,
        "accounts": local_accounts or accounts,
        "transactions": local_txns or transactions,
        "obligations": obligations,
        "syncedAt": now,
        "stale": bool(sync_errors),
        "syncErrors": sync_errors,
        "ledgerSource": "sqlite",
    }
