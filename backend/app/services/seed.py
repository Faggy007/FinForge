"""Демо-сиды календаря и остатков для сценариев gap / growth / stable."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import BankAccount, CalendarEvent, FeedEvent, LoanApplication

DemoScenario = str  # gap | growth | stable

# Остаток, при котором сид-календарь gap даёт классический разрыв −860 000 ₽
DEMO_GAP_BALANCE = 1_080_000
DEMO_STABLE_BALANCE = 4_500_000
DEMO_GROWTH_BALANCE = 3_200_000

# Единый р/с с Customer Data mock (acc-4821) — иначе UI прыгает 0001 ↔ 4821
DEMO_PRIMARY_ACCOUNT_ID = "acc-4821"
DEMO_PRIMARY_ACCOUNT_NUMBER = "40702810900000004821"

# Обратная совместимость
DEMO_AVAILABLE_BALANCE = DEMO_GAP_BALANCE

CASH_GAP_EVENT_SPECS: list[dict] = [
    {
        "id": "event-salary-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "Выплата заработной платы",
        "amount": 420_000,
        "category": "SALARY",
        "source": "TRANSACTION_PATTERN",
        "requirement": "MANDATORY",
        "flexibility": "FIXED",
        "recurrence_template_id": "template-salary-001",
    },
    {
        "id": "event-supplier-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "Оплата поставщику ООО «Продукт-Сибирь»",
        "amount": 1_240_000,
        "category": "SUPPLIER",
        "source": "USER",
        "requirement": "MANDATORY",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО Продукт-Сибирь",
    },
    {
        "id": "event-tax-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "ЕНП (НДС и взносы)",
        "amount": 280_000,
        "category": "TAX",
        "source": "TRANSACTION_PATTERN",
        "requirement": "MANDATORY",
        "flexibility": "FIXED",
    },
    {
        "id": "event-income-001",
        "date": "2026-11-08",
        "type": "INCOME",
        "title": "Оплата от ООО «Вектор-Снаб»",
        "amount": 750_000,
        "category": "OTHER",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО Вектор-Снаб",
    },
    {
        "id": "event-income-002",
        "date": "2026-11-12",
        "type": "INCOME",
        "title": "Оплата по договору №128",
        "amount": 1_200_000,
        "category": "OTHER",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО ДомПроект",
    },
]

STABLE_EVENT_SPECS: list[dict] = [
    {
        "id": "event-salary-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "Выплата заработной платы",
        "amount": 420_000,
        "category": "SALARY",
        "source": "TRANSACTION_PATTERN",
        "requirement": "MANDATORY",
        "flexibility": "FIXED",
        "recurrence_template_id": "template-salary-001",
    },
    {
        "id": "event-tax-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "ЕНП (НДС и взносы)",
        "amount": 280_000,
        "category": "TAX",
        "source": "TRANSACTION_PATTERN",
        "requirement": "MANDATORY",
        "flexibility": "FIXED",
    },
    {
        "id": "event-supplier-001",
        "date": "2026-11-05",
        "type": "EXPENSE",
        "title": "Оплата поставщику ООО «Продукт-Сибирь»",
        "amount": 620_000,
        "category": "SUPPLIER",
        "source": "USER",
        "requirement": "MANDATORY",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО Продукт-Сибирь",
    },
    {
        "id": "event-income-001",
        "date": "2026-10-25",
        "type": "INCOME",
        "title": "Эквайринг и поступления от клиентов",
        "amount": 1_100_000,
        "category": "OTHER",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО Вектор-Снаб",
    },
    {
        "id": "event-income-002",
        "date": "2026-11-08",
        "type": "INCOME",
        "title": "Оплата по договору №128",
        "amount": 1_200_000,
        "category": "OTHER",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО ДомПроект",
    },
]

GROWTH_EVENT_SPECS: list[dict] = [
    {
        "id": "event-salary-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "Выплата заработной платы",
        "amount": 420_000,
        "category": "SALARY",
        "source": "TRANSACTION_PATTERN",
        "requirement": "MANDATORY",
        "flexibility": "FIXED",
        "recurrence_template_id": "template-salary-001",
    },
    {
        "id": "event-tax-001",
        "date": "2026-10-28",
        "type": "EXPENSE",
        "title": "ЕНП (НДС и взносы)",
        "amount": 280_000,
        "category": "TAX",
        "source": "TRANSACTION_PATTERN",
        "requirement": "MANDATORY",
        "flexibility": "FIXED",
    },
    {
        "id": "event-supplier-001",
        "date": "2026-11-10",
        "type": "EXPENSE",
        "title": "Оплата поставщику ООО «Продукт-Сибирь»",
        "amount": 480_000,
        "category": "SUPPLIER",
        "source": "USER",
        "requirement": "MANDATORY",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО Продукт-Сибирь",
    },
    {
        "id": "event-equipment-001",
        "date": "2026-11-20",
        "type": "EXPENSE",
        "title": "Закупка ЧПУ-оборудования (проект цеха)",
        "amount": 3_500_000,
        "category": "EQUIPMENT",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО СтанкоСибирь",
    },
    {
        "id": "event-income-001",
        "date": "2026-11-05",
        "type": "INCOME",
        "title": "Оплата от ООО «Вектор-Снаб»",
        "amount": 750_000,
        "category": "OTHER",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО Вектор-Снаб",
    },
    {
        "id": "event-income-002",
        "date": "2026-11-12",
        "type": "INCOME",
        "title": "Оплата по договору №128",
        "amount": 1_200_000,
        "category": "OTHER",
        "source": "USER",
        "requirement": "PLANNED",
        "flexibility": "MOVABLE",
        "counterparty_name": "ООО ДомПроект",
    },
]

_SCENARIO_FEED = {
    "gap": (
        "DEMO_RESET",
        "Сценарий: кассовый разрыв",
        "Снова активен дефицит на 28 октября — сравните 3 способа закрыть пик",
    ),
    "stable": (
        "DEMO_STABLE",
        "Сценарий: норма",
        "Запас ликвидности устойчив, критического дефицита нет",
    ),
    "growth": (
        "DEMO_GROWTH",
        "Сценарий: инвестиции",
        "Кейс закупки ЧПУ на 3,5 млн ₽ — подберите инвестиционное финансирование",
    ),
}


def _apply_event_spec(event: CalendarEvent, organization_id: str, spec: dict) -> None:
    event.organization_id = organization_id
    event.date = spec["date"]
    event.type = spec["type"]
    event.title = spec["title"]
    event.amount = spec["amount"]
    event.currency = "RUB"
    event.category = spec["category"]
    event.source = spec["source"]
    event.financial_layer = (
        "POTENTIAL_INCOME" if spec["type"] == "INCOME" else "POTENTIAL_EXPENSE"
    )
    event.requirement = spec["requirement"]
    event.flexibility = spec["flexibility"]
    event.match_status = "POTENTIAL"
    event.matched_amount = 0
    event.recurrence_template_id = spec.get("recurrence_template_id")
    event.counterparty_name = spec.get("counterparty_name")


def seed_cash_gap_calendar(db: Session, organization_id: str) -> list[CalendarEvent]:
    """Потенциальные события, которых нет в моке как готовый прогноз."""
    created: list[CalendarEvent] = []
    for spec in CASH_GAP_EVENT_SPECS:
        existing = db.get(CalendarEvent, spec["id"])
        if existing:
            continue
        event = CalendarEvent(id=spec["id"])
        _apply_event_spec(event, organization_id, spec)
        db.add(event)
        created.append(event)

    if created:
        db.add(
            FeedEvent(
                id=f"feed-{uuid4().hex[:10]}",
                organization_id=organization_id,
                type="FORECAST_READY",
                title="Обнаружен риск кассового разрыва",
                description="Проверьте платежный календарь на 28 октября",
                requires_action=True,
                target_type="FORECAST",
                target_id="forecast-current",
            )
        )

    return created


def _reset_demo_balances(db: Session, organization_id: str, balance: int) -> None:
    """Один активный р/с = mock acc-4821; прочие CLOSED (P2: без скачков маски)."""
    accounts = list(
        db.scalars(
            select(BankAccount).where(BankAccount.organization_id == organization_id)
        )
    )
    primary = db.get(BankAccount, DEMO_PRIMARY_ACCOUNT_ID)
    if primary is None:
        primary = BankAccount(
            id=DEMO_PRIMARY_ACCOUNT_ID,
            organization_id=organization_id,
            account_number=DEMO_PRIMARY_ACCOUNT_NUMBER,
            name="Основной расчётный счёт",
            balance_available=balance,
            balance_current=balance,
            is_primary=True,
            status="ACTIVE",
        )
        db.add(primary)
    else:
        primary.organization_id = organization_id
        primary.account_number = DEMO_PRIMARY_ACCOUNT_NUMBER
        primary.name = "Основной расчётный счёт"
        primary.balance_available = balance
        primary.balance_current = balance
        primary.is_primary = True
        primary.status = "ACTIVE"

    for acc in accounts:
        if acc.id == DEMO_PRIMARY_ACCOUNT_ID:
            continue
        acc.is_primary = False
        acc.status = "CLOSED"
        acc.balance_available = 0
        acc.balance_current = 0


def _cancel_applications(db: Session, organization_id: str) -> int:
    """Отмена заявок со снятием выдачи с баланса и графика платежей."""
    from app.deps import BankContext
    from app.services.loan_application_service import _cancel_application_side_effects

    apps = list(
        db.scalars(
            select(LoanApplication).where(LoanApplication.organization_id == organization_id)
        )
    )
    ctx = BankContext(
        user_id="demo-reset",
        organization_id=organization_id,
        session_id="demo-reset",
        correlation_id="demo-reset",
    )
    cancelled = 0
    for app in apps:
        if app.status == "CANCELLED" and not app.issued:
            continue
        if app.status != "CANCELLED" or app.issued:
            _cancel_application_side_effects(db, ctx, app)
            cancelled += 1
        app.status = "CANCELLED"
        app.issued = False
        app.signed = False
    return cancelled


def _purge_demo_ledger_noise(db: Session, organization_id: str) -> int:
    """Удаляет выдачи/симуляции из выписки — иначе Операции и баланс «грязные» после демо."""
    from app.db.models import EventMatch, LedgerTransaction
    from sqlalchemy import select as sa_select

    dirty = list(
        db.scalars(
            sa_select(LedgerTransaction)
            .where(LedgerTransaction.organization_id == organization_id)
            .where(
                LedgerTransaction.source.in_(
                    ["BANK_PRODUCT", "BANK_SIMULATION", "RISK_SCENARIO"]
                )
            )
        )
    )
    dirty_ids = {row.id for row in dirty}
    if dirty_ids:
        for match in list(db.scalars(sa_select(EventMatch))):
            if match.transaction_id in dirty_ids:
                db.delete(match)
        for row in dirty:
            db.delete(row)
    return len(dirty_ids)


def _purge_feed(db: Session, organization_id: str) -> int:
    rows = list(
        db.scalars(
            select(FeedEvent).where(FeedEvent.organization_id == organization_id)
        )
    )
    for row in rows:
        db.delete(row)
    return len(rows)


def _apply_event_specs(
    db: Session,
    organization_id: str,
    specs: list[dict],
) -> tuple[int, int]:
    restored = 0
    seed_ids = {s["id"] for s in specs}
    for spec in specs:
        row = db.get(CalendarEvent, spec["id"])
        if row is None:
            row = CalendarEvent(id=spec["id"])
            db.add(row)
        _apply_event_spec(row, organization_id, spec)
        restored += 1

    # Демо-сброс чистит и график кредита из моков: иначе яма глубже 860к
    # и выданный овердрафт оставляет «ложный» остаточный разрыв.
    extras = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == organization_id)
            .where(CalendarEvent.id.notin_(seed_ids))
        )
    )
    for row in extras:
        db.delete(row)
    return restored, len(extras)


def reset_demo(db: Session, organization_id: str, scenario: DemoScenario = "gap") -> dict:
    """Сброс демо под выбранный сценарий: заявки, календарь, остаток."""
    scen = (scenario or "gap").lower().strip()
    if scen not in {"gap", "growth", "stable"}:
        scen = "gap"

    if scen == "stable":
        specs = STABLE_EVENT_SPECS
        balance = DEMO_STABLE_BALANCE
    elif scen == "growth":
        specs = GROWTH_EVENT_SPECS
        balance = DEMO_GROWTH_BALANCE
    else:
        specs = CASH_GAP_EVENT_SPECS
        balance = DEMO_GAP_BALANCE

    cancelled = _cancel_applications(db, organization_id)
    purged_txns = _purge_demo_ledger_noise(db, organization_id)
    purged_feed = _purge_feed(db, organization_id)
    restored, removed = _apply_event_specs(db, organization_id, specs)
    _reset_demo_balances(db, organization_id, balance)

    # Сброс локальных часов демо к эталонной AS_OF_DATE — иначе статусы платежей «залипают»
    from datetime import datetime, timezone

    from app.config import settings
    from app.db.models import SyncState

    state = db.get(SyncState, organization_id)
    if state is None:
        state = SyncState(organization_id=organization_id, seeded=True)
        db.add(state)
    state.simulation_date = settings.as_of_date
    state.seeded = True
    # Помечаем sync свежим: иначе GET /dashboard сразу дернет полный sync и
    # pattern-/loan-события снова раздуют эталонный gap.
    state.last_sync_at = datetime.now(timezone.utc).replace(tzinfo=None)

    feed_type, feed_title, feed_desc = _SCENARIO_FEED[scen]
    db.add(
        FeedEvent(
            id=f"feed-{uuid4().hex[:10]}",
            organization_id=organization_id,
            type=feed_type,
            title=feed_title,
            description=feed_desc,
            requires_action=scen != "stable",
            target_type="FORECAST" if scen == "gap" else "FINANCING",
            target_id="forecast-current" if scen != "growth" else "investment-case",
        )
    )
    db.commit()
    return {
        "scenario": scen,
        "cancelledApplications": cancelled,
        "restoredEvents": restored,
        "removedExtraEvents": removed,
        "purgedLedgerTransactions": purged_txns,
        "purgedFeedEvents": purged_feed,
        "availableBalance": balance,
    }


def reset_cash_gap_demo(db: Session, organization_id: str) -> dict:
    """Обратная совместимость: сброс к кассовому разрыву."""
    return reset_demo(db, organization_id, scenario="gap")


def upsert_loan_schedule_events(
    db: Session,
    organization_id: str,
    obligations: list[dict],
) -> None:
    expected_ids: set[str] = set()
    for obl in obligations:
        schedule = obl.get("schedule") or []
        if not schedule:
            next_payment = obl.get("nextPayment") or {
                "paymentDate": obl.get("nextPaymentDate"),
                "amount": obl.get("monthlyPayment"),
            }
            schedule = [next_payment]
        lender = (obl.get("lender") or {}).get("name") or "Альфа-Банка"
        obligation_id = obl.get("obligationId", "x")
        for payment in schedule:
            if (payment.get("status") or "PLANNED") not in {"PLANNED", "SCHEDULED"}:
                continue
            payment_date = payment.get("paymentDate") or payment.get("date")
            amount = int(payment.get("amount") or 0)
            if not payment_date or amount <= 0:
                continue
            event_id = f"loan-{obligation_id}-{payment_date}"
            expected_ids.add(event_id)
            event = db.get(CalendarEvent, event_id)
            if event is None:
                event = CalendarEvent(id=event_id)
                db.add(event)
                event.match_status = "POTENTIAL"
                event.matched_amount = 0
            event.organization_id = organization_id
            event.date = payment_date
            event.type = "EXPENSE"
            event.title = f"Платеж по кредиту {lender}"
            event.amount = amount
            event.currency = "RUB"
            event.category = "LOAN_PAYMENT"
            event.source = "BANK_LOAN_SCHEDULE"
            event.financial_layer = "POTENTIAL_EXPENSE"
            event.requirement = "MANDATORY"
            event.flexibility = "FIXED"
            event.counterparty_name = lender

    obsolete = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == organization_id)
            .where(CalendarEvent.source == "BANK_LOAN_SCHEDULE")
        )
    )
    for event in obsolete:
        if event.id not in expected_ids:
            db.delete(event)
