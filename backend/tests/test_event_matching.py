from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import CalendarEvent, EventMatch, LedgerTransaction
from app.deps import BankContext
from app.services import event_service


def _session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def _ctx() -> BankContext:
    return BankContext("user-1", "org-1", "session-1", "correlation-1")


def test_candidate_direction_and_match_close_potential() -> None:
    db = _session()
    db.add(CalendarEvent(
        id="event-income",
        organization_id="org-1",
        date="2026-11-12",
        type="INCOME",
        title="Оплата по договору 128",
        amount=1_200_000,
        currency="RUB",
        category="REVENUE",
        source="USER",
        financial_layer="POTENTIAL_INCOME",
        requirement="PLANNED",
        flexibility="MOVABLE",
        match_status="POTENTIAL",
        matched_amount=0,
        counterparty_name="ООО ДомПроект",
    ))
    db.add_all([
        LedgerTransaction(
            id="txn-credit", organization_id="org-1", account_id="acc-1",
            booking_date="2026-11-13", direction="CREDIT", amount=1_200_000,
            currency="RUB", title="Оплата по договору 128", counterparty_name="ООО ДомПроект",
            category="REVENUE", source="BANK_STATEMENT",
        ),
        LedgerTransaction(
            id="txn-debit", organization_id="org-1", account_id="acc-1",
            booking_date="2026-11-13", direction="DEBIT", amount=1_200_000,
            currency="RUB", title="Оплата по договору 128", counterparty_name="ООО ДомПроект",
            category="SUPPLIER", source="BANK_STATEMENT",
        ),
    ])
    db.commit()

    candidates = event_service.list_match_candidates(db, _ctx(), "event-income")
    assert [item["transactionId"] for item in candidates["items"]] == ["txn-credit"]
    assert candidates["items"][0]["recommended"] is True

    result = event_service.match_event(
        db, _ctx(), "event-income", {"transactionId": "txn-credit"}
    )
    assert result["event"]["matchStatus"] == "MATCHED"
    assert result["event"]["matchedAmount"] == 1_200_000
    assert db.scalar(select(EventMatch).where(EventMatch.event_id == "event-income")) is not None

