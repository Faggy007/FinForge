from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.adapters.product_catalog import ProductCatalogClient, ProductCatalogError
from app.config import settings
from app.db.models import FinancingIntent, FinancingRecommendation, FinancingSelection
from app.deps import BankContext
from app.domain.financing_match import (
    NeedProfile,
    gap_duration_days,
    purpose_label,
    select_products,
    suggested_liquidity_amount,
)
from app.services.dashboard_service import build_dashboard, _as_of

DISCLAIMER = "Предварительная рекомендация, не являющаяся одобрением"


def _err(code: str, message: str, ctx: BankContext, status: int = 400) -> HTTPException:
    return HTTPException(
        status_code=status,
        detail={
            "code": code,
            "message": message,
            "details": [],
            "correlationId": ctx.correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
    )


def _shortfall_without_inflows(dashboard: dict) -> int:
    total = int(dashboard["balances"]["total"])
    mandatory = 0
    for event in dashboard.get("upcomingEvents") or []:
        if event.get("type") != "EXPENSE":
            continue
        if event.get("requirement") != "MANDATORY":
            continue
        remaining = int(event.get("amount") or 0) - int(event.get("matchedAmount") or 0)
        mandatory += max(remaining, 0)
    return max(mandatory - total, 0)


def _linked_event_ids(dashboard: dict) -> list[str]:
    ids: list[str] = []
    for event in dashboard.get("upcomingEvents") or []:
        if event.get("requirement") == "MANDATORY" or event.get("type") == "INCOME":
            ids.append(event["id"])
    return ids[:8]


def _next_inflow_date(dashboard: dict) -> str | None:
    for event in dashboard.get("upcomingEvents") or []:
        if event.get("type") == "INCOME":
            return event.get("date")
    return None


def _can_service_debt(dashboard: dict, extra_monthly: int = 50_000) -> bool:
    history = dashboard.get("cashFlowHistory") or []
    if not history:
        return True
    avg_net = sum(int(p.get("netCashFlow") or 0) for p in history) / len(history)
    has_inflow = any(e.get("type") == "INCOME" for e in dashboard.get("upcomingEvents") or [])
    if has_inflow and dashboard["forecast"].get("cashGapAmount") is not None:
        return True
    return avg_net > extra_monthly


def list_recommendations(db: Session, ctx: BankContext) -> dict:
    dashboard = build_dashboard(db, ctx, forecast_days=60)
    alarm = dashboard["forecast"]["alarmLevel"]
    gap_amount = dashboard["forecast"].get("cashGapAmount")
    gap_date = dashboard["forecast"].get("cashGapDate")
    reserve = int(dashboard["reserve"]["recommendedAmount"])
    shortfall = _shortfall_without_inflows(dashboard)
    linked = _linked_event_ids(dashboard)
    inflow_date = _next_inflow_date(dashboard)
    as_of_str = _as_of(db, ctx.organization_id).isoformat()
    gap_days = gap_duration_days(gap_date, inflow_date, as_of_str)

    db.execute(
        delete(FinancingRecommendation).where(
            FinancingRecommendation.organization_id == ctx.organization_id
        )
    )

    items: list[dict] = []

    if alarm == "CRITICAL_DEFICIT":
        non_credit = FinancingRecommendation(
            id=f"rec-{uuid4().hex[:8]}",
            organization_id=ctx.organization_id,
            kind="COST_REDUCTION",
            alarm_level=alarm,
            title="Сначала сократите или перенесите необязательные расходы",
            purpose="CASH_GAP",
            suggested_amount=0,
            suggested_term_months=0,
            gap_days=gap_days,
            payload_json=json.dumps(
                {
                    "reason": {
                        "date": gap_date,
                        "shortfallWithoutInflows": shortfall,
                        "linkedEventIds": linked,
                    },
                    "nonFinancialActions": [
                        "Перенести необязательные расходы",
                        "Ускорить получение ожидаемых поступлений",
                        "Разбить крупный платёж поставщику",
                    ],
                },
                ensure_ascii=False,
            ),
        )
        db.add(non_credit)
        items.append(
            {
                "recommendationId": non_credit.id,
                "kind": non_credit.kind,
                "alarmLevel": alarm,
                "title": non_credit.title,
                "purpose": non_credit.purpose,
                "suggestedAmount": 0,
                "suggestedTermMonths": 0,
                "reason": {
                    "date": gap_date,
                    "shortfallWithoutInflows": shortfall,
                    "linkedEventIds": linked,
                },
                "suggestedAction": "ADJUST_FORECAST",
                "nonFinancialActions": [
                    "Перенести необязательные расходы",
                    "Ускорить получение ожидаемых поступлений",
                    "Разбить крупный платёж поставщику",
                ],
                "conditional": False,
                "disclaimer": DISCLAIMER,
            }
        )

        suggested = suggested_liquidity_amount(gap_amount, reserve)
        credit_rec = FinancingRecommendation(
            id=f"rec-{uuid4().hex[:8]}",
            organization_id=ctx.organization_id,
            kind="LIQUIDITY_SUPPORT",
            alarm_level=alarm,
            title="Условно рассмотрите резервное финансирование после антикризисных мер",
            purpose="CASH_GAP",
            suggested_amount=suggested,
            suggested_term_months=1,
            gap_days=gap_days,
            payload_json=json.dumps(
                {
                    "reason": {
                        "date": gap_date,
                        "shortfallWithoutInflows": shortfall,
                        "cashGapAmount": gap_amount,
                        "linkedEventIds": linked,
                    },
                    "conditional": True,
                },
                ensure_ascii=False,
            ),
        )
        db.add(credit_rec)
        items.append(
            {
                "recommendationId": credit_rec.id,
                "kind": credit_rec.kind,
                "alarmLevel": alarm,
                "title": credit_rec.title,
                "purpose": credit_rec.purpose,
                "suggestedAmount": suggested,
                "suggestedTermMonths": 1,
                "reason": {
                    "date": gap_date,
                    "shortfallWithoutInflows": shortfall,
                    "cashGapAmount": gap_amount,
                    "linkedEventIds": linked,
                },
                "suggestedAction": "COMPARE_FINANCING_OPTIONS",
                "nonFinancialActions": None,
                "conditional": True,
                "disclaimer": DISCLAIMER,
            }
        )

    elif alarm in {"DEPENDENT_ON_INFLOWS", "LOW_RESERVE"}:
        suggested = suggested_liquidity_amount(gap_amount, reserve)
        if suggested > 0:
            rec = FinancingRecommendation(
                id=f"rec-{uuid4().hex[:8]}",
                organization_id=ctx.organization_id,
                kind="LIQUIDITY_SUPPORT",
                alarm_level=alarm,
                title="Подготовьте подушку ликвидности для защиты от задержек оплат",
                purpose="CASH_GAP",
                suggested_amount=suggested,
                suggested_term_months=1,
                gap_days=gap_days,
                payload_json=json.dumps(
                    {
                        "reason": {
                            "date": gap_date,
                            "cashGapAmount": gap_amount,
                            "recommendedReserve": reserve,
                        }
                    },
                    ensure_ascii=False,
                ),
            )
            db.add(rec)
            items.append(
                {
                    "recommendationId": rec.id,
                    "kind": rec.kind,
                    "alarmLevel": alarm,
                    "title": rec.title,
                    "purpose": rec.purpose,
                    "suggestedAmount": suggested,
                    "suggestedTermMonths": 1,
                    "reason": {
                        "date": gap_date,
                        "cashGapAmount": gap_amount,
                        "recommendedReserve": reserve,
                    },
                    "suggestedAction": "COMPARE_FINANCING_OPTIONS",
                    "nonFinancialActions": None,
                    "conditional": False,
                    "disclaimer": DISCLAIMER,
                }
            )

    elif alarm in {"NORMAL", "COMFORTABLE", "READY_FOR_GROWTH"}:
        can_grow = _can_service_debt(dashboard, extra_monthly=60_000)
        rec = FinancingRecommendation(
            id=f"rec-{uuid4().hex[:8]}",
            organization_id=ctx.organization_id,
            kind="GROWTH_SUPPORT",
            alarm_level=alarm,
            title="Запас устойчивости позволяет масштабировать бизнес",
            purpose="EQUIPMENT",
            suggested_amount=2_000_000 if can_grow else 0,
            suggested_term_months=36 if can_grow else 0,
            gap_days=None,
            payload_json=json.dumps(
                {
                    "canServiceDebt": can_grow,
                    "suggestedPurposes": ["EQUIPMENT", "EXPANSION", "WORKING_CAPITAL"],
                },
                ensure_ascii=False,
            ),
        )
        db.add(rec)
        items.append(
            {
                "recommendationId": rec.id,
                "kind": rec.kind,
                "alarmLevel": alarm,
                "title": rec.title,
                "purpose": rec.purpose,
                "suggestedAmount": rec.suggested_amount,
                "suggestedTermMonths": rec.suggested_term_months,
                "reason": {
                    "stableCashFlow": can_grow,
                    "reserveCoverage": "COMFORTABLE",
                },
                "suggestedAction": "CREATE_DEVELOPMENT_INTENT",
                "nonFinancialActions": None,
                "conditional": False,
                "disclaimer": DISCLAIMER,
            }
        )

    db.commit()
    return {"items": items}


def create_intent(db: Session, ctx: BankContext, payload: dict) -> dict:
    purpose = payload.get("purpose")
    if not purpose:
        raise _err("INVALID_INTENT", "Укажите цель финансирования (purpose)", ctx)

    project_cost = payload.get("projectCost")
    own_contrib = payload.get("ownContribution") or 0
    requested = payload.get("requestedAmount")
    if requested is None:
        if project_cost is not None:
            requested = max(int(project_cost) - int(own_contrib), 0)
        else:
            requested = 1_000_000

    intent = FinancingIntent(
        id=f"intent-{uuid4().hex[:8]}",
        organization_id=ctx.organization_id,
        purpose=purpose,
        project_cost=project_cost,
        own_contribution=own_contrib,
        requested_amount=requested,
        desired_term_months=payload.get("desiredTermMonths") or 36,
        description=payload.get("description"),
    )
    db.add(intent)
    db.commit()

    return {
        "intentId": intent.id,
        "purpose": intent.purpose,
        "requestedAmount": intent.requested_amount,
        "desiredTermMonths": intent.desired_term_months,
    }


def search_options(db: Session, ctx: BankContext, payload: dict) -> dict:
    recommendation_id = payload.get("recommendationId")
    intent_id = payload.get("intentId")
    if bool(recommendation_id) == bool(intent_id):
        raise _err("INVALID_SEARCH", "Передайте recommendationId или intentId", ctx)

    dashboard = build_dashboard(db, ctx, forecast_days=60)
    gap_amount = dashboard["forecast"].get("cashGapAmount")
    gap_date = dashboard["forecast"].get("cashGapDate")
    inflow_date = _next_inflow_date(dashboard)
    reserve = int(dashboard["reserve"]["recommendedAmount"])
    as_of_str = _as_of(db, ctx.organization_id).isoformat()

    if recommendation_id:
        rec = db.get(FinancingRecommendation, recommendation_id)
        if rec is None or rec.organization_id != ctx.organization_id:
            raise _err("RECOMMENDATION_NOT_FOUND", "Рекомендация не найдена", ctx, 404)
        if rec.kind == "COST_REDUCTION" and rec.suggested_amount <= 0:
            raise _err(
                "FINANCING_NOT_APPLICABLE",
                "Сначала выполните нефинансовые меры из рекомендации",
                ctx,
            )
        purpose = rec.purpose
        amount = rec.suggested_amount or suggested_liquidity_amount(gap_amount, reserve)
        term = rec.suggested_term_months or 12
        gap_days = rec.gap_days if rec.gap_days is not None else gap_duration_days(gap_date, inflow_date, as_of_str)
        allow_credit = True
    else:
        intent = db.get(FinancingIntent, intent_id)
        if intent is None or intent.organization_id != ctx.organization_id:
            raise _err("INTENT_NOT_FOUND", "Цель финансирования не найдена", ctx, 404)
        purpose = intent.purpose
        amount = intent.requested_amount
        term = intent.desired_term_months or (36 if purpose in {"EQUIPMENT", "EXPANSION"} else 12)
        gap_days = gap_duration_days(gap_date, inflow_date, as_of_str)
        allow_credit = True

    need = NeedProfile(
        purpose=purpose,
        amount=amount,
        term_months=term,
        gap_days=gap_days,
        alarm_level=dashboard["forecast"]["alarmLevel"],
        has_linked_inflow=inflow_date is not None,
        allow_credit=allow_credit,
    )

    catalog_client = ProductCatalogClient()
    try:
        catalog = catalog_client.list_products(
            ctx.user_id,
            ctx.correlation_id,
            purpose=purpose if purpose != "CASH_GAP" else "CASH_GAP",
        )
        if not catalog:
            catalog = catalog_client.list_products(ctx.user_id, ctx.correlation_id)
    except ProductCatalogError as exc:
        raise _err("CATALOG_UNAVAILABLE", str(exc), ctx, 503) from exc

    selected = select_products(catalog, need, limit=3)
    options: list[dict] = []
    for item in selected:
        product = item["product"]
        code = product["productCode"]
        suggested_amount = item["suggestedAmount"]
        term_months = item["termMonths"]
        try:
            quote = catalog_client.create_quote(
                ctx.user_id,
                ctx.correlation_id,
                organization_id=ctx.organization_id,
                product_code=code,
                purpose=purpose,
                requested_amount=suggested_amount,
                term_months=term_months,
                calculation_date=as_of_str,
            )
        except ProductCatalogError:
            quote = {}

        if quote and quote.get("eligibleByProductRules") is False:
            continue

        rate = float(quote.get("estimatedRate") or ((product.get("rate") or {}).get("min") or 0) + 2.5)
        monthly = int(quote.get("estimatedMonthlyPayment") or 0)
        total_payment = int(quote.get("estimatedTotalPayment") or monthly * term_months)
        estimated_cost = max(total_payment - suggested_amount, 0)

        options.append(
            {
                "optionId": f"option-{uuid4().hex[:8]}",
                "productCode": code,
                "productName": product.get("name") or code,
                "purpose": purpose_label(purpose),
                "whySelected": item["whySelected"],
                "suggestedAmount": suggested_amount,
                "termMonths": term_months,
                "estimatedAnnualRate": rate,
                "estimatedMonthlyPayment": monthly,
                "estimatedCost": estimated_cost,
                "quoteId": quote.get("quoteId"),
                "isPreliminary": True,
            }
        )

    selection = FinancingSelection(
        id=f"selection-{uuid4().hex[:8]}",
        organization_id=ctx.organization_id,
        recommendation_id=recommendation_id,
        intent_id=intent_id,
        purpose=purpose,
        requested_amount=amount,
        options_json=json.dumps(options, ensure_ascii=False),
    )
    db.add(selection)
    db.commit()

    return {
        "selectionId": selection.id,
        "options": options,
        "disclaimer": "Предварительный подбор не является одобрением кредита",
    }
