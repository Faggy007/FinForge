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


def test_simulation_clock_isolated_per_organization() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    ctx_a = BankContext("user-1", "org-alpha", "session-1", "correlation-1")
    ctx_b = BankContext("user-2", "org-beta", "session-2", "correlation-2")

    simulation_service.set_clock("2026-11-20", db, ctx_a)
    assert simulation_service.get_clock(db, ctx_a)["currentDate"] == "2026-11-20"
    assert dashboard_service._as_of(db, "org-alpha").isoformat() == "2026-11-20"

    assert simulation_service.get_clock(db, ctx_b)["currentDate"] != "2026-11-20"
    assert dashboard_service._as_of(db, "org-beta").isoformat() != "2026-11-20"


def test_bank_only_simulation_matches_existing_event_and_is_cleared_on_restart() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    ctx = BankContext("user-1", "org-1", "session-1", "correlation-1")
    existing = CalendarEvent(
        id="existing-tax", organization_id="org-1", date="2026-10-24",
        type="EXPENSE", title="Единый налоговый платёж · ЕНП за октябрь 2026",
        amount=280_000, currency="RUB", category="TAX", source="USER",
        financial_layer="POTENTIAL_EXPENSE", requirement="MANDATORY",
        flexibility="FIXED", match_status="POTENTIAL", matched_amount=0,
        counterparty_name="ФНС России",
    )
    db.add(existing)
    db.commit()

    result = simulation_service.run_scenario(db, ctx, {
        "scenario": "tax", "potentialDate": "2026-10-24", "bankDate": "2026-10-24",
        "amount": 280_000, "title": "Единый налоговый платёж",
        "counterpartyName": "ФНС России", "reference": "ЕНП за октябрь 2026",
        "autoMatch": True, "createPotential": False,
    })
    assert result["autoMatched"] is True
    assert result["potential"]["id"] == "existing-tax"
    assert db.get(CalendarEvent, "existing-tax").match_status == "MATCHED"

    removed = simulation_service.clear_temporary_data(db)
    assert removed == {"transactions": 1, "events": 0, "matches": 1}
    assert db.get(CalendarEvent, "existing-tax").match_status == "POTENTIAL"
    assert db.scalar(select(LedgerTransaction).where(LedgerTransaction.source == "BANK_SIMULATION")) is None
