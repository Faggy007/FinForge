"""Правила подбора предварительных вариантов финансирования."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NeedProfile:
    purpose: str
    amount: int
    term_months: int
    gap_days: int
    alarm_level: str
    has_linked_inflow: bool
    allow_credit: bool


# порядок предпочтения кодов продукта для liquidity / development
LIQUIDITY_ORDER = [
    "OVERDRAFT",
    "REVOLVING_CREDIT_LINE",
    "WORKING_CAPITAL_LOAN",
]
DEVELOPMENT_ORDER = [
    "INVESTMENT_LOAN",
    "WORKING_CAPITAL_LOAN",
    "REVOLVING_CREDIT_LINE",
]


def clamp_amount(amount: int, product: dict) -> int:
    bounds = product.get("amount") or {}
    lo = int(bounds.get("min") or 0)
    hi = int(bounds.get("max") or amount)
    return max(lo, min(amount, hi))


def clamp_term(term: int, product: dict) -> int:
    bounds = product.get("termMonths") or {}
    lo = int(bounds.get("min") or 1)
    hi = int(bounds.get("max") or term)
    return max(lo, min(term, hi))


def preferred_codes(need: NeedProfile) -> list[str]:
    if need.purpose in {"EQUIPMENT", "EXPANSION", "VEHICLE"}:
        return list(DEVELOPMENT_ORDER)

    if need.gap_days <= 14 and need.has_linked_inflow:
        return ["OVERDRAFT", "REVOLVING_CREDIT_LINE", "WORKING_CAPITAL_LOAN"]
    if need.gap_days <= 45 or need.has_linked_inflow:
        return ["REVOLVING_CREDIT_LINE", "OVERDRAFT", "WORKING_CAPITAL_LOAN"]
    return ["WORKING_CAPITAL_LOAN", "REVOLVING_CREDIT_LINE", "OVERDRAFT"]


def why_selected(need: NeedProfile, product_code: str) -> list[str]:
    reasons: list[str] = []
    if need.gap_days > 0:
        reasons.append(f"Разрыв длится около {need.gap_days} дн.")
    if need.has_linked_inflow:
        reasons.append("Есть связанное потенциальное поступление")
    if product_code == "OVERDRAFT":
        reasons.append("Подходит для короткого кассового разрыва")
    elif product_code == "REVOLVING_CREDIT_LINE":
        reasons.append("Можно использовать как резерв ликвидности")
    elif product_code == "WORKING_CAPITAL_LOAN":
        reasons.append("Фиксированная сумма под оборотную задачу")
    elif product_code == "INVESTMENT_LOAN":
        reasons.append("Соответствует инвестиционной цели развития")
    if need.alarm_level == "CRITICAL_DEFICIT":
        reasons.append("Сумма рассчитана под закрытие дефицита с запасом")
    return reasons[:4]


def purpose_label(purpose: str) -> str:
    mapping = {
        "CASH_GAP": "Закрыть временный кассовый разрыв",
        "WORKING_CAPITAL": "Пополнить оборотные средства",
        "EQUIPMENT": "Финансировать покупку оборудования",
        "EXPANSION": "Финансировать развитие бизнеса",
        "CONTRACT": "Исполнить контракт",
        "PURCHASE": "Закупка товара или сырья",
        "VEHICLE": "Приобретение транспорта",
    }
    return mapping.get(purpose, "Финансирование потребности бизнеса")


def select_products(catalog: list[dict], need: NeedProfile, limit: int = 3) -> list[dict]:
    if not need.allow_credit or need.amount <= 0:
        return []

    by_code = {p["productCode"]: p for p in catalog}
    chosen: list[dict] = []
    for code in preferred_codes(need):
        product = by_code.get(code)
        if not product:
            continue
        purposes = product.get("purposes") or []
        if need.purpose not in purposes and need.purpose != "CASH_GAP":
            # для CASH_GAP продукты уже отфильтрованы каталогом
            if code not in {"OVERDRAFT", "REVOLVING_CREDIT_LINE", "WORKING_CAPITAL_LOAN"}:
                continue
        if need.purpose == "CASH_GAP" and "CASH_GAP" not in purposes and "WORKING_CAPITAL" not in purposes:
            continue
        amount = clamp_amount(need.amount, product)
        term = clamp_term(need.term_months, product)
        # продукт должен допускать сумму после clamp в своих границах
        bounds = product.get("amount") or {}
        if amount < int(bounds.get("min") or 0):
            continue
        chosen.append(
            {
                "product": product,
                "suggestedAmount": amount,
                "termMonths": term,
                "whySelected": why_selected(need, code),
            }
        )
        if len(chosen) >= limit:
            break
    return chosen


def suggested_liquidity_amount(deficit: int | None, reserve: int) -> int:
    """Дефицит + операционный запас (не больше рекомендуемого резерва)."""
    base = abs(deficit or 0)
    buffer = min(max(int(reserve * 0.25), 100_000), 300_000)
    return base + buffer


def gap_duration_days(gap_date: str | None, inflow_date: str | None, as_of: str) -> int:
    from datetime import date

    start = date.fromisoformat(gap_date or as_of)
    if inflow_date:
        end = date.fromisoformat(inflow_date)
        return max((end - start).days, 1)
    return 14
