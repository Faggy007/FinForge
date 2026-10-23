"""Прогноз остатка и уровни финансовой тревоги."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Iterable, Literal

AlarmLevel = Literal[
    "CRITICAL_DEFICIT",
    "INFLOW_DEPENDENT",
    "LOW_RESERVE",
    "READY_FOR_GROWTH",
    "INSUFFICIENT_DATA",
]

SEVERITY = {
    "CRITICAL_DEFICIT": 4,
    "INFLOW_DEPENDENT": 3,
    "LOW_RESERVE": 2,
    "READY_FOR_GROWTH": 1,
    "INSUFFICIENT_DATA": 0,
}


@dataclass(frozen=True)
class PotentialEvent:
    id: str
    event_date: date
    amount: int  # всегда > 0
    direction: Literal["INCOME", "EXPENSE"]
    title: str
    mandatory: bool
    remaining_amount: int | None = None  # если частично закрыто

    @property
    def open_amount(self) -> int:
        if self.remaining_amount is not None:
            return max(self.remaining_amount, 0)
        return self.amount


@dataclass
class ForecastPoint:
    date: str
    balance: int


@dataclass
class ForecastDriver:
    event_id: str
    date: str
    impact: int
    title: str


@dataclass
class ForecastResult:
    alarm_level: AlarmLevel
    horizon_days: int
    recommended_reserve: int
    minimum_balance: int
    minimum_balance_date: str | None
    cash_gap_amount: int | None
    cash_gap_date: str | None
    points: list[ForecastPoint]
    drivers: list[ForecastDriver]
    summary: str
    limitations: list[str]


def _day_level(f: int, i: int, e: int, r: int) -> AlarmLevel:
    if f + i < e:
        return "CRITICAL_DEFICIT"
    if f < e <= f + i:
        return "INFLOW_DEPENDENT"
    if e <= f < e + r:
        return "LOW_RESERVE"
    return "READY_FOR_GROWTH"


def _summary(level: AlarmLevel, horizon: int, gap_date: str | None, gap_amount: int | None) -> str:
    if level == "CRITICAL_DEFICIT":
        if gap_date and gap_amount is not None:
            return (
                f"В ближайшие {horizon} дней прогнозируется дефицит "
                f"{abs(gap_amount):,} ₽ (с {gap_date})".replace(",", " ")
            )
        return f"В ближайшие {horizon} дней обязательные расходы не покрываются ожидаемыми поступлениями"
    if level == "INFLOW_DEPENDENT":
        return "Устойчивость зависит от своевременных поступлений"
    if level == "LOW_RESERVE":
        return "Обязательные расходы покрыты, но запас ниже рекомендуемого"
    if level == "READY_FOR_GROWTH":
        return f"В ближайшие {horizon} дней дефицита средств не ожидается"
    return "Недостаточно данных для прогноза"


def _apply_stress(events: Iterable[PotentialEvent], stress_percent: int) -> list[PotentialEvent]:
    """Стресс снижает потенциальные поступления (0 / 10 / 20)."""
    if stress_percent <= 0:
        return list(events)
    factor = max(0.0, (100 - stress_percent) / 100.0)
    adjusted: list[PotentialEvent] = []
    for event in events:
        if event.direction != "INCOME":
            adjusted.append(event)
            continue
        open_amount = int(event.open_amount * factor)
        adjusted.append(
            replace(
                event,
                remaining_amount=open_amount,
                amount=max(event.amount, open_amount),
            )
        )
    return adjusted


def build_forecast(
    *,
    as_of: date,
    horizon_days: int,
    current_balance: int,
    events: Iterable[PotentialEvent],
    recommended_reserve: int,
    stress_percent: int = 0,
) -> ForecastResult:
    if horizon_days not in (30, 60, 90):
        raise ValueError("horizon_days must be 30, 60 or 90")
    if stress_percent not in (0, 10, 20):
        raise ValueError("stress_percent must be 0, 10 or 20")

    if current_balance is None:
        return ForecastResult(
            alarm_level="INSUFFICIENT_DATA",
            horizon_days=horizon_days,
            recommended_reserve=recommended_reserve,
            minimum_balance=0,
            minimum_balance_date=None,
            cash_gap_amount=None,
            cash_gap_date=None,
            points=[],
            drivers=[],
            summary="Недостаточно данных для прогноза",
            limitations=["Нет актуального остатка по счетам"],
        )

    open_events = [
        e
        for e in _apply_stress(events, stress_percent)
        if e.open_amount > 0 and e.event_date >= as_of
    ]
    end = as_of + timedelta(days=horizon_days - 1)

    by_day_income: dict[date, list[PotentialEvent]] = {}
    by_day_expense: dict[date, list[PotentialEvent]] = {}
    for event in open_events:
        if event.event_date > end:
            continue
        if event.direction == "INCOME":
            by_day_income.setdefault(event.event_date, []).append(event)
        elif event.mandatory:
            by_day_expense.setdefault(event.event_date, []).append(event)

    points: list[ForecastPoint] = []
    drivers: list[ForecastDriver] = []
    cumulative_i = 0
    cumulative_e = 0
    running = current_balance
    worst_level: AlarmLevel = "READY_FOR_GROWTH"
    min_balance = current_balance
    min_balance_date = as_of.isoformat()
    cash_gap_date: str | None = None
    cash_gap_amount: int | None = None

    for offset in range(horizon_days):
        day = as_of + timedelta(days=offset)
        day_income = sum(e.open_amount for e in by_day_income.get(day, []))
        day_expense = sum(e.open_amount for e in by_day_expense.get(day, []))
        cumulative_i += day_income
        cumulative_e += day_expense
        running += day_income - day_expense

        for event in by_day_income.get(day, []):
            drivers.append(
                ForecastDriver(
                    event_id=event.id,
                    date=day.isoformat(),
                    impact=event.open_amount,
                    title=event.title,
                )
            )
        for event in by_day_expense.get(day, []):
            drivers.append(
                ForecastDriver(
                    event_id=event.id,
                    date=day.isoformat(),
                    impact=-event.open_amount,
                    title=event.title,
                )
            )

        level = _day_level(current_balance, cumulative_i, cumulative_e, recommended_reserve)
        if SEVERITY[level] > SEVERITY[worst_level]:
            worst_level = level

        if running < min_balance:
            min_balance = running
            min_balance_date = day.isoformat()

        # Риск разрыва — максимальная потребность в деньгах, а не только
        # величина первого отрицательного остатка. Дата должна относиться
        # к той же точке, что и сумма.
        if running < 0 and (cash_gap_amount is None or running < cash_gap_amount):
            cash_gap_date = day.isoformat()
            cash_gap_amount = running

        points.append(ForecastPoint(date=day.isoformat(), balance=running))

    # Точки по дням нужны фронту для графика — не прореживаем.

    limitations = [
        "Учитываются только счета Альфа-Банка и известные регулярные операции",
    ]
    if horizon_days > 60:
        limitations.append("Точность снижается после 60 дней")
    if stress_percent > 0:
        limitations.append(f"Применён стресс-сценарий: поступления −{stress_percent}%")

    # Сортируем драйверы по |impact| и оставляем топ
    drivers_sorted = sorted(drivers, key=lambda d: abs(d.impact), reverse=True)[:8]

    return ForecastResult(
        alarm_level=worst_level,
        horizon_days=horizon_days,
        recommended_reserve=recommended_reserve,
        minimum_balance=min_balance,
        minimum_balance_date=min_balance_date,
        cash_gap_amount=cash_gap_amount,
        cash_gap_date=cash_gap_date,
        points=points,
        drivers=drivers_sorted,
        summary=_summary(worst_level, horizon_days, cash_gap_date, cash_gap_amount),
        limitations=limitations,
    )


def recommend_reserve(average_monthly_expense: int) -> int:
    if average_monthly_expense <= 0:
        return 500_000
    return max(int(average_monthly_expense * 0.5), 300_000)
