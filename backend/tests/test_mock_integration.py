from datetime import date

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import BankAccount, CalendarEvent, Counterparty, LedgerTransaction
from app.services import ledger_service
from app.services.seed import upsert_loan_schedule_events


def _session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def _txn(txn_id: str, booking_date: str, purpose: str, amount: int = 420_000) -> dict:
    return {
        "transactionId": txn_id,
        "accountId": "acc-4821",
        "bookingDate": booking_date,
        "direction": "DEBIT",
        "amount": {"value": amount, "currency": "RUB"},
        "counterparty": {
            "name": "Сотрудники ООО Вектор",
            "inn": "5406999001",
            "accountNumber": "40817810000000000001",
        },
        "paymentPurpose": purpose,
    }


def test_mock_account_balance_and_transaction_details_are_imported() -> None:
    db = _session()
    ledger_service.upsert_accounts_from_mock(db, "org-1", [{
        "accountId": "acc-4821",
        "accountNumber": "40702810900000004821",
        "currency": "RUB",
        "status": "ACTIVE",
        "balance": {"current": 1_180_000, "available": 1_080_000},
    }])
    ledger_service.upsert_transactions_from_mock(
        db,
        "org-1",
        [_txn("txn-1", "2026-10-15", "Заработная плата за октябрь")],
    )
    ledger_service.upsert_counterparties_from_transactions(
        db,
        "org-1",
        [_txn("txn-1", "2026-10-15", "Заработная плата за октябрь")],
    )
    db.commit()

    account = db.get(BankAccount, "acc-4821")
    transaction = db.get(LedgerTransaction, "txn-1")
    counterparty = db.scalar(select(Counterparty).where(Counterparty.inn == "5406999001"))
    assert account and account.balance_available == 1_080_000
    assert transaction and transaction.title == "Заработная плата за октябрь"
    assert transaction.category == "SALARY"
    assert counterparty and "40817810000000000001" in counterparty.note


def test_recurring_transactions_build_future_calendar_events() -> None:
    db = _session()
    txns = [
        _txn(f"salary-{month}", f"2026-{month:02d}-15", f"Заработная плата за {month:02d}.2026")
        for month in range(3, 11)
    ]
    ledger_service.upsert_transactions_from_mock(db, "org-1", txns)
    created = ledger_service.rebuild_recurring_calendar_events(
        db, "org-1", as_of=date(2026, 10, 21), months_ahead=3
    )
    db.commit()

    rows = list(db.scalars(select(CalendarEvent).order_by(CalendarEvent.date)))
    assert created == 3
    assert [row.date for row in rows] == ["2026-11-15", "2026-12-15", "2027-01-15"]
    assert all(row.source == "TRANSACTION_PATTERN" for row in rows)


def test_full_loan_schedule_is_added_without_duplicate_next_payment() -> None:
    db = _session()
    obligation = {
        "obligationId": "loan-77",
        "lender": {"name": "АО Альфа-Банк"},
        "monthlyPayment": 40_000,
        "nextPaymentDate": "2026-11-05",
        "nextPayment": {"paymentDate": "2026-11-05", "amount": 40_000},
        "schedule": [
            {"paymentDate": "2026-11-05", "amount": 40_000, "status": "PLANNED"},
            {"paymentDate": "2026-12-05", "amount": 40_000, "status": "PLANNED"},
        ],
    }
    upsert_loan_schedule_events(db, "org-1", [obligation])
    db.commit()

    rows = list(db.scalars(select(CalendarEvent).order_by(CalendarEvent.date)))
    assert [row.date for row in rows] == ["2026-11-05", "2026-12-05"]
    assert all(row.source == "BANK_LOAN_SCHEDULE" for row in rows)
