from __future__ import annotations

import re


_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("SALARY", re.compile(r"зарплат|заработн|оклад", re.I)),
    ("RENT", re.compile(r"аренд", re.I)),
    ("TAX", re.compile(r"налог|ндс|енп|фнс|взнос", re.I)),
    ("LOAN_PAYMENT", re.compile(r"кредит|займ|овердрафт|погашен", re.I)),
    ("SUPPLIER", re.compile(r"поставк|сырь|товар|закуп", re.I)),
    ("UTILITIES", re.compile(r"коммунал|электро|водоснаб|газ", re.I)),
    ("EQUIPMENT", re.compile(r"оборудован|станк", re.I)),
]

_MONTHS_PATTERN = re.compile(
    r"за\s+(?:январ|феврал|март|апрел|ма[ейя]|июн|июл|август|сентябр|октябр|ноябр|декабр|[0-9]{1,2}\s*кв|[0-9]{4})",
    re.I,
)


def categorize_purpose(purpose: str | None) -> str:
    text = purpose or ""
    for category, pattern in _RULES:
        if pattern.search(text):
            return category
    return "OTHER"


def is_likely_recurring(purpose: str | None, category: str) -> bool:
    if category in {"SALARY", "RENT", "TAX", "LOAN_PAYMENT", "UTILITIES"}:
        return True
    text = (purpose or "").lower()
    return bool(
        "ежемесяч" in text
        or "регулярн" in text
        or "периодич" in text
        or _MONTHS_PATTERN.search(text)
    )
