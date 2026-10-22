from __future__ import annotations

from datetime import datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataClient, CustomerDataError
from app.db.models import CalendarEvent, SyncState
from app.deps import BankContext
from app.services import ledger_service
from app.services.seed import seed_cash_gap_calendar, upsert_loan_schedule_events

NOVOSIBIRSK = timezone(timedelta(hours=7))


def sync_organization(db: Session, ctx: BankContext) -> dict:
    client = CustomerDataClient()
    organization: dict = {"organizationId": ctx.organization_id}
    accounts: list[dict] = []
    obligations: list[dict] = []
    transactions: list[dict] = []
    mock_ok = True

    try:
        organization = client.get_organization(
            ctx.organization_id, ctx.user_id, ctx.correlation_id
        )
        accounts = client.get_accounts(
            ctx.organization_id, ctx.user_id, ctx.correlation_id
        )
        obligations = client.get_credit_obligations(
            ctx.organization_id, ctx.user_id, ctx.correlation_id
        )
        for account in accounts:
            if account.get("status") and account["status"] != "ACTIVE":
                continue
            if account.get("currency") and account["currency"] != "RUB":
                continue
            account_id = account["accountId"]
            transactions.extend(
                client.get_transactions(
                    account_id, ctx.user_id, ctx.correlation_id
                )
            )
    except CustomerDataError:
        mock_ok = False

    # --- SQLite ledger: счета и фактические операции ---
    if accounts:
        ledger_service.upsert_accounts_from_mock(db, ctx.organization_id, accounts)
    if transactions:
        ledger_service.upsert_transactions_from_mock(db, ctx.organization_id, transactions)
    ledger_service.seed_synthetic_ledger(db, ctx.organization_id)
    ledger_service.seed_counterparties(db, ctx.organization_id)
    local_accounts = ledger_service.list_accounts_as_mock(db, ctx.organization_id)
    ledger_service.seed_data_sources(db, ctx.organization_id, accounts_count=len(local_accounts))

    upsert_loan_schedule_events(db, ctx.organization_id, obligations)

    state = db.get(SyncState, ctx.organization_id)
    if state is None:
        state = SyncState(organization_id=ctx.organization_id, seeded=False)
        db.add(state)

    if not state.seeded:
        existing = db.scalar(
            select(CalendarEvent.id)
            .where(CalendarEvent.organization_id == ctx.organization_id)
            .limit(1)
        )
        if existing is None:
            seed_cash_gap_calendar(db, ctx.organization_id)
        state.seeded = True

    now = datetime.now(NOVOSIBIRSK).replace(tzinfo=None)
    state.last_sync_at = now
    db.commit()

    # Ответ дашборду: предпочитаем локальный ledger
    local_txns = ledger_service.list_transactions_as_mock(db, ctx.organization_id)
    return {
        "organization": organization,
        "accounts": local_accounts or accounts,
        "transactions": local_txns or transactions,
        "obligations": obligations,
        "syncedAt": now,
        "stale": not mock_ok,
        "ledgerSource": "sqlite",
    }
