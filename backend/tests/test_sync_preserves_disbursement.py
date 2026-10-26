"""P0: sync из мока не должен затирать локальную выдачу овердрафта."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import BankAccount, LedgerTransaction
from app.services import ledger_service


def _session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_apply_local_product_credits_restores_overdraft_after_mock_upsert() -> None:
    db = _session()
    org = "org-1842"
    ledger_service.upsert_accounts_from_mock(
        db,
        org,
        [
            {
                "accountId": "acc-4821",
                "accountNumber": "40702810900000004821",
                "currency": "RUB",
                "status": "ACTIVE",
                "balance": {"available": 1_080_000, "current": 1_080_000},
            }
        ],
    )
    account = db.get(BankAccount, "acc-4821")
    assert account is not None
    account.balance_available = 1_940_000
    account.balance_current = 1_940_000
    db.add(
        LedgerTransaction(
            id="loan-disbursement-app-1",
            organization_id=org,
            account_id="acc-4821",
            booking_date="2026-10-21",
            direction="CREDIT",
            amount=860_000,
            currency="RUB",
            title="Выдача: Овердрафт «Экспресс»",
            category="LOAN_DISBURSEMENT",
            source="BANK_PRODUCT",
        )
    )
    db.commit()

    # Как при sync: мок перезаписывает остаток «банковским» значением
    ledger_service.upsert_accounts_from_mock(
        db,
        org,
        [
            {
                "accountId": "acc-4821",
                "accountNumber": "40702810900000004821",
                "currency": "RUB",
                "status": "ACTIVE",
                "balance": {"available": 1_080_000, "current": 1_080_000},
            }
        ],
    )
    assert db.get(BankAccount, "acc-4821").balance_available == 1_080_000

    applied = ledger_service.apply_local_product_credits(db, org)
    db.commit()

    assert applied == 860_000
    assert db.get(BankAccount, "acc-4821").balance_available == 1_940_000
    assert db.get(BankAccount, "acc-4821").balance_current == 1_940_000


def test_reset_demo_purges_disbursements_and_feed() -> None:
    from app.db.models import FeedEvent, LoanApplication
    from app.services.seed import reset_demo

    db = _session()
    org = "org-1842"
    ledger_service.upsert_accounts_from_mock(
        db,
        org,
        [
            {
                "accountId": "acc-4821",
                "currency": "RUB",
                "status": "ACTIVE",
                "balance": {"available": 1_940_000, "current": 1_940_000},
            }
        ],
    )
    db.add(
        LedgerTransaction(
            id="loan-disbursement-dirty",
            organization_id=org,
            account_id="acc-4821",
            booking_date="2026-10-21",
            direction="CREDIT",
            amount=860_000,
            currency="RUB",
            title="Выдача",
            category="LOAN_DISBURSEMENT",
            source="BANK_PRODUCT",
        )
    )
    db.add(
        FeedEvent(
            id="feed-old-1",
            organization_id=org,
            type="LOAN_ISSUED",
            title="Старая выдача",
            description="мусор",
        )
    )
    db.add(
        LoanApplication(
            id="app-old",
            organization_id=org,
            product_code="OVERDRAFT",
            product_name="Овердрафт",
            amount=860_000,
            status="ISSUED",
            issued=True,
            signed=True,
        )
    )
    db.commit()

    stats = reset_demo(db, org, scenario="gap")

    assert stats["availableBalance"] == 1_080_000
    assert stats["purgedLedgerTransactions"] >= 1
    assert stats["purgedFeedEvents"] >= 1
    assert db.get(LedgerTransaction, "loan-disbursement-dirty") is None
    assert db.get(BankAccount, "acc-4821").balance_available == 1_080_000
    assert db.get(LoanApplication, "app-old").status == "CANCELLED"
    assert db.get(LoanApplication, "app-old").issued is False
    from sqlalchemy import select

    feeds = list(db.scalars(select(FeedEvent).where(FeedEvent.organization_id == org)))
    assert len(feeds) == 1
    assert feeds[0].type == "DEMO_RESET"
