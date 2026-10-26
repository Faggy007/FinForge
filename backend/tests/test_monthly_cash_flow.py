from datetime import date

from app.domain.analytics import monthly_cash_flow


def test_monthly_cash_flow_dedupes_identical_simulation_rows():
    txns = [
        {
            "bookingDate": "2026-09-15",
            "direction": "CREDIT",
            "amount": {"value": 100_000, "currency": "RUB"},
            "title": "Оплата по договору",
        },
        {
            "bookingDate": "2026-09-15",
            "direction": "CREDIT",
            "amount": {"value": 100_000, "currency": "RUB"},
            "title": "Оплата по договору",
        },
        {
            "bookingDate": "2026-09-15",
            "direction": "DEBIT",
            "amount": {"value": 40_000, "currency": "RUB"},
            "title": "Аренда",
        },
    ]
    result = monthly_cash_flow(txns, months=2, as_of=date(2026, 10, 21))
    sep = next(p for p in result["periods"] if p["month"] == "2026-09")
    assert sep["income"] == 100_000
    assert sep["expense"] == 40_000
    assert result["source"] == "ledger"


def test_monthly_cash_flow_keeps_empty_months():
    result = monthly_cash_flow([], months=3, as_of=date(2026, 10, 21))
    assert len(result["periods"]) == 3
    assert all(p["income"] == 0 and p["expense"] == 0 for p in result["periods"])
