from __future__ import annotations

import json
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.adapters.product_catalog import ProductCatalogClient, ProductCatalogError
from app.config import settings
from app.db.models import FinancingSelection, FinancingSimulation
from app.deps import BankContext
from app.services.dashboard_service import build_dashboard


def _err(code: str, message: str, ctx: BankContext, status: int = 400) -> HTTPException:
    return HTTPException(
        status_code=status,
        detail={
            "code": code,
            "message": message,
            "details": [],
            "correlationId": ctx.correlation_id,
        },
    )


def create_simulation(db: Session, ctx: BankContext, payload: dict) -> dict:
    amount = int(payload.get("amount") or 0)
    term_months = int(payload.get("termMonths") or 1)
    product_code = payload.get("productCode")
    option_id = payload.get("optionId")
    selection_id = payload.get("selectionId")
    desired_date = payload.get("desiredDisbursementDate") or settings.as_of_date

    product_name = payload.get("productName") or product_code or "Финансирование"
    quote_id = payload.get("quoteId")

    if option_id and selection_id:
        selection = db.get(FinancingSelection, selection_id)
        if selection and selection.organization_id == ctx.organization_id:
            options = json.loads(selection.options_json or "[]")
            match = next((o for o in options if o.get("optionId") == option_id), None)
            if match:
                product_code = match.get("productCode")
                product_name = match.get("productName") or product_code
                amount = int(match.get("suggestedAmount") or amount)
                term_months = int(match.get("termMonths") or term_months)
                quote_id = match.get("quoteId") or quote_id

    if not product_code or amount <= 0:
        raise _err("INVALID_SIMULATION", "Нужны productCode/optionId и amount", ctx)

    if not quote_id:
        client = ProductCatalogClient()
        try:
            quote = client.create_quote(
                ctx.user_id,
                ctx.correlation_id,
                organization_id=ctx.organization_id,
                product_code=product_code,
                purpose=payload.get("purpose") or "CASH_GAP",
                requested_amount=amount,
                term_months=max(term_months, 1),
                calculation_date=settings.as_of_date,
            )
            quote_id = quote.get("quoteId")
            rate = float(quote.get("estimatedRate") or 0)
            monthly = int(quote.get("estimatedMonthlyPayment") or 0)
            cost = max(int(quote.get("estimatedTotalPayment") or 0) - amount, 0)
        except ProductCatalogError:
            rate = 22.5
            monthly = int(amount * 0.02)
            cost = monthly
    else:
        rate = float(payload.get("estimatedAnnualRate") or 22.5)
        monthly = int(payload.get("estimatedMonthlyPayment") or amount * 0.02)
        cost = int(payload.get("estimatedCost") or monthly)

    before_dash = build_dashboard(db, ctx, forecast_days=60)
    before = before_dash["forecast"]

    # after: условно добавляем сумму финансирования к минимуму
    after_min = int(before.get("minimumBalance") or 0) + amount
    after_alarm = (
        "READY_FOR_GROWTH"
        if after_min >= before_dash["reserve"]["recommendedAmount"]
        else "LOW_RESERVE"
        if after_min >= 0
        else "CRITICAL_DEFICIT"
    )

    result = {
        "simulationId": f"sim-{uuid4().hex[:8]}",
        "productCode": product_code,
        "productName": product_name,
        "quoteId": quote_id,
        "before": {
            "alarmLevel": before.get("alarmLevel"),
            "minimumBalance": before.get("minimumBalance"),
            "minimumBalanceDate": before.get("minimumBalanceDate"),
            "cashGapAmount": before.get("cashGapAmount"),
        },
        "after": {
            "alarmLevel": after_alarm,
            "minimumBalance": after_min,
            "minimumBalanceDate": before.get("minimumBalanceDate"),
            "newDebt": amount,
            "estimatedPayment": monthly,
            "estimatedCost": cost,
            "estimatedAnnualRate": rate,
        },
        "longTermEffects": [
            "Появится новый долг",
            "Возникнут процентные расходы",
            "При задержке поступления задолженность сохранится дольше",
        ],
        "stressTest": {
            "scenario": "EXPECTED_INFLOW_DELAYED_30_DAYS",
            "minimumBalance": after_min - int(amount * 0.2),
            "result": "SURVIVES_WITH_LOW_RESERVE" if after_min > 0 else "CRITICAL",
        },
        "isPreliminary": True,
        "desiredDisbursementDate": desired_date,
        "amount": amount,
        "termMonths": term_months,
    }

    row = FinancingSimulation(
        id=result["simulationId"],
        organization_id=ctx.organization_id,
        product_code=product_code,
        product_name=product_name,
        amount=amount,
        term_months=term_months,
        quote_id=quote_id,
        option_id=option_id,
        payload_json=json.dumps(result, ensure_ascii=False),
    )
    db.add(row)
    db.commit()
    return result
