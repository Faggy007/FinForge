"""После выдачи овердрафта прогноз не должен оставлять «хвост» разрыва."""

from app.domain.forecast_engine import ForecastPoint, ForecastResult
from app.services.dashboard_service import _apply_liquidity_to_forecast


def _forecast_with_trough(trough: int) -> ForecastResult:
    return ForecastResult(
        alarm_level="CRITICAL_DEFICIT",
        horizon_days=30,
        recommended_reserve=500_000,
        minimum_balance=trough,
        minimum_balance_date="2026-11-05",
        cash_gap_amount=trough,
        cash_gap_date="2026-11-05",
        points=[
            ForecastPoint(date="2026-10-21", balance=1_080_000),
            ForecastPoint(date="2026-11-05", balance=trough),
            ForecastPoint(date="2026-11-10", balance=trough + 200_000),
        ],
        drivers=[],
        summary="Кассовый разрыв",
        limitations=[],
    )


def test_liquidity_limit_covers_full_trough_even_if_approved_slightly_lower():
    # Одобрено 860к, а яма −900к из‑за графика кредита / округления
    forecast = _forecast_with_trough(-900_000)
    updated, applied = _apply_liquidity_to_forecast(forecast, limit=860_000)
    assert applied is True
    assert updated.minimum_balance >= 0
    assert updated.cash_gap_amount is None
    assert min(p.balance for p in updated.points) >= 0


def test_liquidity_limit_shifts_points_when_enough():
    forecast = _forecast_with_trough(-860_000)
    updated, applied = _apply_liquidity_to_forecast(forecast, limit=1_000_000)
    assert applied is True
    assert updated.minimum_balance == 140_000
    assert updated.cash_gap_amount is None
