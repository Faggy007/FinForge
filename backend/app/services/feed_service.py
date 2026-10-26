"""Запись событий в ленту кабинета (SQLite feed_events)."""

from __future__ import annotations

import json
from uuid import uuid4

from sqlalchemy.orm import Session

from app.db.models import FeedEvent


def add_feed_event(
    db: Session,
    *,
    organization_id: str,
    type: str,
    title: str,
    description: str = "",
    requires_action: bool = False,
    target_type: str | None = None,
    target_id: str | None = None,
) -> FeedEvent:
    row = FeedEvent(
        id=f"feed-{uuid4().hex[:10]}",
        organization_id=organization_id,
        type=type,
        title=title,
        description=description,
        requires_action=requires_action,
        target_type=target_type,
        target_id=target_id,
    )
    db.add(row)
    return row


_DECISION_TITLES = {
    "APPROVED": "Банк одобрил заявку",
    "APPROVED_WITH_CHANGES": "Банк одобрил заявку с изменениями",
    "REJECTED": "Банк отказал по заявке",
    "NEED_MORE_DATA": "Банк запросил дополнительные данные",
    "MANUAL_REVIEW": "Заявка направлена на ручное рассмотрение",
}


def feed_loan_decision(db: Session, organization_id: str, app) -> None:
    status = getattr(app, "status", "") or ""
    title = _DECISION_TITLES.get(status, f"Статус заявки: {status}")
    product = getattr(app, "product_name", None) or getattr(app, "product_code", "") or "кредитный продукт"
    amount = int(getattr(app, "amount", 0) or 0)
    description = f"{product}: {amount:,} ₽".replace(",", " ")
    if status == "APPROVED_WITH_CHANGES":
        try:
            offer = json.loads(getattr(app, "offer_json", None) or "{}")
            approved = offer.get("approvedAmount")
            if approved:
                description += f". Одобрено {int(approved):,} ₽".replace(",", " ")
        except Exception:
            pass
    add_feed_event(
        db,
        organization_id=organization_id,
        type=f"LOAN_{status}" if status else "LOAN_UPDATE",
        title=title,
        description=description,
        requires_action=status in {"APPROVED", "APPROVED_WITH_CHANGES", "NEED_MORE_DATA"},
        target_type="LOAN_APPLICATION",
        target_id=getattr(app, "id", None),
    )


def feed_loan_submitted(db: Session, organization_id: str, app) -> None:
    product = getattr(app, "product_name", None) or "кредитный продукт"
    amount = int(getattr(app, "amount", 0) or 0)
    add_feed_event(
        db,
        organization_id=organization_id,
        type="LOAN_SUBMITTED",
        title="Заявка отправлена в банк",
        description=f"{product}: {amount:,} ₽ — проверки ФНС и БКИ".replace(",", " "),
        requires_action=False,
        target_type="LOAN_APPLICATION",
        target_id=getattr(app, "id", None),
    )


def feed_loan_issued(db: Session, organization_id: str, app, issued_amount: int) -> None:
    product = getattr(app, "product_name", None) or "кредитный продукт"
    add_feed_event(
        db,
        organization_id=organization_id,
        type="LOAN_ISSUED",
        title="Лимит выдан и активирован",
        description=f"{product}: зачислено {issued_amount:,} ₽".replace(",", " "),
        requires_action=False,
        target_type="LOAN_APPLICATION",
        target_id=getattr(app, "id", None),
    )
