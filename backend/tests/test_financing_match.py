from app.domain.financing_match import NeedProfile, select_products, suggested_liquidity_amount


CATALOG = [
    {
        "productCode": "OVERDRAFT",
        "name": "Овердрафт",
        "purposes": ["CASH_GAP", "WORKING_CAPITAL"],
        "amount": {"min": 100000, "max": 3000000},
        "termMonths": {"min": 1, "max": 12},
        "rate": {"min": 22.5, "max": 29.0},
    },
    {
        "productCode": "REVOLVING_CREDIT_LINE",
        "name": "ВКЛ",
        "purposes": ["CASH_GAP", "WORKING_CAPITAL", "CONTRACT"],
        "amount": {"min": 500000, "max": 10000000},
        "termMonths": {"min": 6, "max": 36},
        "rate": {"min": 20.9, "max": 27.5},
    },
    {
        "productCode": "INVESTMENT_LOAN",
        "name": "Инвест",
        "purposes": ["EQUIPMENT", "EXPANSION", "VEHICLE"],
        "amount": {"min": 1000000, "max": 50000000},
        "termMonths": {"min": 12, "max": 84},
        "rate": {"min": 18.9, "max": 25.0},
    },
]


def test_short_gap_prefers_overdraft():
    need = NeedProfile(
        purpose="CASH_GAP",
        amount=900_000,
        term_months=1,
        gap_days=10,
        alarm_level="CRITICAL_DEFICIT",
        has_linked_inflow=True,
        allow_credit=True,
    )
    chosen = select_products(CATALOG, need, limit=3)
    assert chosen
    assert chosen[0]["product"]["productCode"] == "OVERDRAFT"


def test_equipment_prefers_investment():
    need = NeedProfile(
        purpose="EQUIPMENT",
        amount=2_800_000,
        term_months=36,
        gap_days=0,
        alarm_level="READY_FOR_GROWTH",
        has_linked_inflow=False,
        allow_credit=True,
    )
    chosen = select_products(CATALOG, need, limit=2)
    assert chosen[0]["product"]["productCode"] == "INVESTMENT_LOAN"


def test_suggested_amount_adds_buffer():
    assert suggested_liquidity_amount(-860_000, 600_000) == 860_000 + 150_000
