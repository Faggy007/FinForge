from datetime import date

from app.domain.forecast_engine import PotentialEvent, build_forecast, recommend_reserve


def test_critical_deficit_when_expenses_exceed_balance_and_inflows():
    as_of = date(2026, 10, 21)
    events = [
        PotentialEvent("e1", date(2026, 10, 28), 1_500_000, "EXPENSE", "Поставщик", True),
        PotentialEvent("e2", date(2026, 11, 5), 400_000, "INCOME", "Клиент", False),
    ]
    result = build_forecast(
        as_of=as_of,
        horizon_days=60,
        current_balance=1_000_000,
        events=events,
        recommended_reserve=500_000,
    )
    assert result.alarm_level == "CRITICAL_DEFICIT"
    assert result.cash_gap_date == "2026-10-28"
    assert result.minimum_balance < 0


def test_ready_for_growth_with_comfortable_balance():
    as_of = date(2026, 10, 21)
    events = [
        PotentialEvent("e1", date(2026, 10, 28), 100_000, "EXPENSE", "Аренда", True),
    ]
    result = build_forecast(
        as_of=as_of,
        horizon_days=30,
        current_balance=2_000_000,
        events=events,
        recommended_reserve=500_000,
    )
    assert result.alarm_level == "READY_FOR_GROWTH"
    assert result.cash_gap_date is None


def test_cash_gap_reports_the_deepest_deficit_and_its_date():
    as_of = date(2026, 10, 21)
    events = [
        PotentialEvent("e1", date(2026, 10, 28), 1_940_000, "EXPENSE", "Выплаты", True),
        PotentialEvent("e2", date(2026, 11, 5), 40_000, "EXPENSE", "Кредит", True),
        PotentialEvent("e3", date(2026, 11, 8), 750_000, "INCOME", "Клиент", False),
    ]

    result = build_forecast(
        as_of=as_of,
        horizon_days=60,
        current_balance=1_080_000,
        events=events,
        recommended_reserve=500_000,
    )

    assert result.cash_gap_amount == -900_000
    assert result.cash_gap_date == "2026-11-05"
    assert result.minimum_balance == -900_000
    assert result.minimum_balance_date == "2026-11-05"


def test_recommend_reserve_floor():
    assert recommend_reserve(0) == 500_000
    assert recommend_reserve(1_000_000) == 500_000
