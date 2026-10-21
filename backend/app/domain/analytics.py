"""Месячная динамика по фактическим операциям."""

from __future__ import annotations

from collections import defaultdict
from datetime import date


def _amount_value(raw) -> int:
    if isinstance(raw, dict):
        return int(raw.get("value") or 0)
    return int(raw or 0)


def monthly_cash_flow(transactions: list[dict], months: int = 6, as_of: date | None = None) -> dict:
    as_of = as_of or date.today()
    buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"income": 0, "expense": 0})

    for txn in transactions:
        booking = txn.get("bookingDate") or txn.get("documentDate")
        if not booking:
            continue
        month = booking[:7]
        amount = _amount_value(txn.get("amount"))
        direction = (txn.get("direction") or "").upper()
        if direction == "CREDIT":
            buckets[month]["income"] += amount
        elif direction == "DEBIT":
            buckets[month]["expense"] += amount

    # непрерывный ряд месяцев
    periods = []
    year, month = as_of.year, as_of.month
    cursor = []
    for _ in range(months):
        cursor.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    cursor.reverse()

    for key in cursor:
        income = buckets[key]["income"]
        expense = buckets[key]["expense"]
        periods.append(
            {
                "month": key,
                "income": income,
                "expense": expense,
                "netCashFlow": income - expense,
            }
        )

    incomes = [p["income"] for p in periods]
    expenses = [p["expense"] for p in periods]
    avg_income = int(sum(incomes) / len(incomes)) if incomes else 0
    avg_expense = int(sum(expenses) / len(expenses)) if expenses else 0
    current_net = periods[-1]["netCashFlow"] if periods else 0

    return {
        "periods": periods,
        "averageIncome": avg_income,
        "averageExpense": avg_expense,
        "currentNetCashFlow": current_net,
    }
