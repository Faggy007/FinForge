"""Демо-события календаря для сценария кассового разрыва."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import BankAccount, CalendarEvent, FeedEvent, LoanApplication

# Остаток, при котором сид-календарь даёт классический разрыв −860 000 ₽
DEMO_AVAILABLE_BALANCE = 1_080_000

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


def _reset_demo_balances(db: Session, organization_id: str) -> None:
    """Один активный счёт с остатком под демо-разрыв (−860 тыс. ₽)."""
    accounts = list(
        db.scalars(
            select(BankAccount).where(BankAccount.organization_id == organization_id)
        )
    )
    if not accounts:
        db.add(
            BankAccount(
                id=f"acc-{organization_id[-4:] or 'demo'}",
                organization_id=organization_id,
                account_number="40702810900000004821",
                name="Основной расчётный счёт",
                balance_available=DEMO_AVAILABLE_BALANCE,
                balance_current=DEMO_AVAILABLE_BALANCE,
                is_primary=True,
                status="ACTIVE",
            )
        )
        return

    primary = next((a for a in accounts if a.is_primary), accounts[0])
    for acc in accounts:
        if acc.id == primary.id:
            acc.is_primary = True
            acc.status = "ACTIVE"
            acc.balance_available = DEMO_AVAILABLE_BALANCE
            acc.balance_current = DEMO_AVAILABLE_BALANCE
            acc.name = acc.name or "Основной расчётный счёт"
        else:
            # не суммируем в прогноз: иначе разрыв «затягивается»
            acc.is_primary = False
            acc.status = "CLOSED"
            acc.balance_available = 0
            acc.balance_current = 0


def reset_cash_gap_demo(db: Session, organization_id: str) -> dict:
    """Сброс демо: отмена заявок + исходный календарь кассового разрыва."""
    apps = list(
        db.scalars(
            select(LoanApplication).where(LoanApplication.organization_id == organization_id)
        )
    )
    cancelled = 0
    for app in apps:
        if app.status != "CANCELLED":
            app.status = "CANCELLED"
            cancelled += 1
        app.issued = False

    restored = 0
    for spec in CASH_GAP_EVENT_SPECS:
        row = db.get(CalendarEvent, spec["id"])
        if row is None:
            row = CalendarEvent(id=spec["id"])
            db.add(row)
        _apply_event_spec(row, organization_id, spec)
        restored += 1

    # Убираем пользовательские события вне сида (кроме графика кредитов из мока)
    seed_ids = {s["id"] for s in CASH_GAP_EVENT_SPECS}
    extras = list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == organization_id)
            .where(CalendarEvent.id.notin_(seed_ids))
            .where(CalendarEvent.source != "BANK_LOAN_SCHEDULE")
        )
    )
    for row in extras:
        db.delete(row)

    _reset_demo_balances(db, organization_id)

    db.add(
        FeedEvent(
            id=f"feed-{uuid4().hex[:10]}",
            organization_id=organization_id,
            type="DEMO_RESET",
            title="Демо сброшено",
            description="Снова активен сценарий кассового разрыва на 28 октября",
            requires_action=True,
            target_type="FORECAST",
            target_id="forecast-current",
        )
    )
    db.commit()
    return {
        "cancelledApplications": cancelled,
        "restoredEvents": restored,
        "removedExtraEvents": len(extras),
        "availableBalance": DEMO_AVAILABLE_BALANCE,
    }


def upsert_loan_schedule_events(
    db: Session,
    organization_id: str,
    obligations: list[dict],
) -> None:
    for obl in obligations:
        payment_date = obl.get("nextPaymentDate")
        amount = int(obl.get("monthlyPayment") or 0)
        if not payment_date or amount <= 0:
            continue
        event_id = f"loan-{obl.get('obligationId', 'x')}-{payment_date}"
        existing = db.get(CalendarEvent, event_id)
        if existing:
            existing.amount = amount
            existing.date = payment_date
            continue
        db.add(
            CalendarEvent(
                id=event_id,
                organization_id=organization_id,
                date=payment_date,
                type="EXPENSE",
                title="Платеж по кредиту Альфа-Банка",
                amount=amount,
                currency="RUB",
                category="LOAN_PAYMENT",
                source="BANK_LOAN_SCHEDULE",
                financial_layer="POTENTIAL_EXPENSE",
                requirement="MANDATORY",
                flexibility="FIXED",
                match_status="POTENTIAL",
            )
        )
