from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import CalendarEvent, EventMatch, LedgerTransaction
from app.deps import BankContext
from app.services import simulation_service
from app.services import dashboard_service


def test_contract_simulation_creates_bank_fact_and_auto_matches() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    ctx = BankContext("user-1", "org-1", "session-1", "correlation-1")

    result = simulation_service.run_scenario(db, ctx, {
        "scenario": "contract",
        "potentialDate": "2026-10-24",
        "bankDate": "2026-10-24",
        "amount": 1_200_000,
        "title": "Оплата по договору поставки",
        "counterpartyName": "ООО ДомПроект",
        "reference": "Договор №128",
        "autoMatch": True,
    })

    assert result["autoMatched"] is True
    assert result["candidate"]["score"] >= 65
    assert result["transaction"]["source"] == "BANK_SIMULATION"
    event = db.scalar(select(CalendarEvent).where(CalendarEvent.id == result["potential"]["id"]))
    transaction = db.scalar(select(LedgerTransaction).where(LedgerTransaction.id == result["transaction"]["transactionId"]))
    match = db.scalar(select(EventMatch).where(EventMatch.event_id == event.id))
    assert event and event.match_status == "MATCHED"
    assert transaction and transaction.direction == "CREDIT"
    assert match and match.transaction_id == transaction.id


def test_simulation_clock_changes_dashboard_as_of_date() -> None:
    previous = simulation_service.get_clock()["currentDate"]
    try:
        result = simulation_service.set_clock("2026-11-15")
        assert result["currentDate"] == "2026-11-15"
        assert dashboard_service._as_of().isoformat() == "2026-11-15"
    finally:
        simulation_service.set_clock(previous)

