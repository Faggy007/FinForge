"""P2: единый р/с; P3: overrides.gapResolved согласован с прогнозом."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import BankAccount
from app.services.seed import (
    DEMO_PRIMARY_ACCOUNT_ID,
    DEMO_PRIMARY_ACCOUNT_NUMBER,
    reset_demo,
)


def _session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_reset_demo_forces_canonical_account_4821() -> None:
    db = _session()
    org = "org-1842"
    # Старый «грязный» счёт, из‑за которого UI показывал •••• 0001
    db.add(
        BankAccount(
            id="acc-001",
            organization_id=org,
            account_number="40702810900000000001",
            name="Legacy",
            balance_available=1_080_000,
            balance_current=1_080_000,
            is_primary=True,
            status="ACTIVE",
        )
    )
    db.commit()

    reset_demo(db, org, scenario="gap")

    primary = db.get(BankAccount, DEMO_PRIMARY_ACCOUNT_ID)
    assert primary is not None
    assert primary.account_number == DEMO_PRIMARY_ACCOUNT_NUMBER
    assert primary.is_primary is True
    assert primary.status == "ACTIVE"
    assert primary.balance_available == 1_080_000

    legacy = db.get(BankAccount, "acc-001")
    assert legacy is not None
    assert legacy.status == "CLOSED"
    assert legacy.is_primary is False
