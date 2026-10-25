"""Статус платежа относительно локальной даты кабинета (as_of / simulation clock)."""

from __future__ import annotations

from datetime import date

PAYMENT_STATUS_LABELS = {
    "EXECUTED": "Исполнен",
    "OVERDUE": "Просрочен",
    "DUE_TODAY": "К оплате сегодня",
    "PLANNED": "Запланирован",
    "PARTIAL": "Частично исполнен",
    "CANCELLED": "Отменён",
}


def derive_payment_status(
    *,
    match_status: str | None,
    event_date: str | None,
    as_of: date,
    kind: str = "potential",
) -> str:
    """Вычисляемый статус — match_status в БД не мутируем при сдвиге часов."""
    status = (match_status or "").upper()
    layer = (kind or "potential").lower()

    if layer in {"bank", "fact"} or status in {"FACT", "MATCHED"}:
        return "EXECUTED"
    if status == "CANCELLED":
        return "CANCELLED"

    try:
        due = date.fromisoformat(str(event_date or "")[:10])
    except ValueError:
        return "PLANNED" if status != "PARTIALLY_MATCHED" else "PARTIAL"

    if status == "PARTIALLY_MATCHED":
        if due < as_of:
            return "OVERDUE"
        return "PARTIAL"

    if due < as_of:
        return "OVERDUE"
    if due == as_of:
        return "DUE_TODAY"
    return "PLANNED"


def payment_status_label(code: str) -> str:
    return PAYMENT_STATUS_LABELS.get(code, code)
