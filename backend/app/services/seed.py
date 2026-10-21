"""Демо-события календаря для сценария кассового разрыва."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, FeedEvent


def seed_cash_gap_calendar(db: Session, organization_id: str) -> list[CalendarEvent]:
    """Потенциальные события, которых нет в моке как готовый прогноз."""
    specs = [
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

    created: list[CalendarEvent] = []
    for spec in specs:
        existing = db.get(CalendarEvent, spec["id"])
        if existing:
            continue
        event = CalendarEvent(
            id=spec["id"],
            organization_id=organization_id,
            date=spec["date"],
            type=spec["type"],
            title=spec["title"],
            amount=spec["amount"],
            currency="RUB",
            category=spec["category"],
            source=spec["source"],
            financial_layer=(
                "POTENTIAL_INCOME" if spec["type"] == "INCOME" else "POTENTIAL_EXPENSE"
            ),
            requirement=spec["requirement"],
            flexibility=spec["flexibility"],
            match_status="POTENTIAL",
            matched_amount=0,
            recurrence_template_id=spec.get("recurrence_template_id"),
            counterparty_name=spec.get("counterparty_name"),
        )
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
