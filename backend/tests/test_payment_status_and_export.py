from datetime import date
from io import BytesIO

from openpyxl import load_workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import BankAccount, CalendarEvent, LedgerTransaction, SyncState
from app.deps import BankContext
from app.domain.payment_status import derive_payment_status
from app.services import export_service
from app.services.dashboard_service import serialize_event


def test_derive_payment_status_relative_to_as_of():
    as_of = date(2026, 10, 28)
    assert derive_payment_status(match_status="POTENTIAL", event_date="2026-10-20", as_of=as_of) == "OVERDUE"
    assert derive_payment_status(match_status="POTENTIAL", event_date="2026-10-28", as_of=as_of) == "DUE_TODAY"
    assert derive_payment_status(match_status="POTENTIAL", event_date="2026-11-05", as_of=as_of) == "PLANNED"
    assert derive_payment_status(match_status="MATCHED", event_date="2026-10-20", as_of=as_of) == "EXECUTED"
    assert derive_payment_status(match_status="FACT", event_date="2026-10-20", as_of=as_of, kind="bank") == "EXECUTED"


def test_serialize_event_includes_overdue_when_as_of_passes_due_date():
    event = CalendarEvent(
        id="e1",
        organization_id="org-1",
        date="2026-10-28",
        type="EXPENSE",
        title="Зарплата",
        amount=100,
        currency="RUB",
        category="SALARY",
        source="USER",
        financial_layer="POTENTIAL_EXPENSE",
        requirement="MANDATORY",
        flexibility="FIXED",
        match_status="POTENTIAL",
        matched_amount=0,
    )
    payload = serialize_event(event, as_of=date(2026, 11, 1))
    assert payload["paymentStatus"] == "OVERDUE"
    assert payload["paymentStatusLabel"] == "Просрочен"


def test_export_xlsx_reads_calendar_and_ledger_from_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    db.add(SyncState(organization_id="org-1", seeded=True, simulation_date="2026-11-01"))
    db.add(
        BankAccount(
            id="acc-1",
            organization_id="org-1",
            account_number="40702810900000004821",
            name="Основной",
            balance_available=1_000_000,
            balance_current=1_000_000,
            is_primary=True,
            status="ACTIVE",
        )
    )
    db.add(
        CalendarEvent(
            id="event-salary-001",
            organization_id="org-1",
            date="2026-10-28",
            type="EXPENSE",
            title="Выплата заработной платы",
            amount=420_000,
            currency="RUB",
            category="SALARY",
            source="USER",
            financial_layer="POTENTIAL_EXPENSE",
            requirement="MANDATORY",
            flexibility="FIXED",
            match_status="POTENTIAL",
            matched_amount=0,
            counterparty_name="Сотрудники",
        )
    )
    db.add(
        LedgerTransaction(
            id="txn-1",
            organization_id="org-1",
            account_id="acc-1",
            booking_date="2026-10-15",
            direction="DEBIT",
            amount=50_000,
            currency="RUB",
            title="Комиссия банка",
            counterparty_name="Альфа-Банк",
            category="FEE",
            source="BANK_STATEMENT",
        )
    )
    db.commit()

    ctx = BankContext("user-1", "org-1", "session-1", "corr-1")
    payload = export_service.build_payment_register_xlsx(db, ctx)
    assert payload[:2] == b"PK"  # zip/xlsx signature

    wb = load_workbook(BytesIO(payload))
    assert "Реестр платежей" in wb.sheetnames
    sheet = wb["Реестр платежей"]
    values = [[cell.value for cell in row] for row in sheet.iter_rows(min_row=1, max_row=5)]
    assert values[0][0] == "Дата"
    titles = {row[2] for row in values[1:] if row[2]}
    assert "Выплата заработной платы" in titles
    assert "Комиссия банка" in titles
    statuses = {row[6] for row in values[1:] if row[6]}
    assert "Просрочен" in statuses
    assert "Исполнен" in statuses
