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
    """Грубая проверка: средний net cash flow выдерживает новый платёж."""
    history = dashboard.get("cashFlowHistory") or []
    if not history:
        return True
    avg_net = sum(int(p.get("netCashFlow") or 0) for p in history) / len(history)
    # для демо cash-gap avg может быть отрицательным в текущем месяце —
    # считаем обслуживаемым, если разрыв конечный и есть будущие поступления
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

    # пересоздаём рекомендации под актуальный снимок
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
                    "suggestedAction": "ADJUST_FORECAST",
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
        items.append(_rec_response(non_credit))

        if _can_service_debt(dashboard):
            amount = suggested_liquidity_amount(gap_amount, reserve)
            credit = FinancingRecommendation(
                id=f"rec-{uuid4().hex[:8]}",
                organization_id=ctx.organization_id,
                kind="LIQUIDITY_SUPPORT",
                alarm_level=alarm,
                title="Условно рассмотрите резервное финансирование после антикризисных мер",
                purpose="CASH_GAP",
                suggested_amount=amount,
                suggested_term_months=1 if gap_days <= 14 else 12,
                gap_days=gap_days,
                payload_json=json.dumps(
                    {
                        "reason": {
                            "date": gap_date,
                            "shortfallWithoutInflows": shortfall,
                            "cashGapAmount": gap_amount,
                            "linkedEventIds": linked,
                        },
                        "suggestedAction": "COMPARE_FINANCING_OPTIONS",
                        "conditional": True,
                    },
                    ensure_ascii=False,
                ),
            )
            db.add(credit)
            items.append(_rec_response(credit))

    elif alarm == "INFLOW_DEPENDENT":
        deficit_for_amount = gap_amount if gap_amount is not None else -shortfall
        amount = suggested_liquidity_amount(deficit_for_amount, reserve)
        rec = FinancingRecommendation(
            id=f"rec-{uuid4().hex[:8]}",
            organization_id=ctx.organization_id,
            kind="LIQUIDITY_SUPPORT",
            alarm_level=alarm,
            title="Подготовьте резерв на случай задержки поступления",
            purpose="CASH_GAP",
            suggested_amount=max(amount, 100_000),
            suggested_term_months=12,
            gap_days=gap_days,
            payload_json=json.dumps(
                {
                    "reason": {
                        "date": gap_date or as_of_str,
                        "shortfallWithoutInflows": shortfall,
                        "linkedEventIds": linked,
                    },
                    "suggestedAction": "COMPARE_FINANCING_OPTIONS",
                },
                ensure_ascii=False,
            ),
        )
        db.add(rec)
        items.append(_rec_response(rec))

    elif alarm == "LOW_RESERVE":
        amount = max(reserve - int(dashboard["reserve"]["amount"]), 300_000)
        rec = FinancingRecommendation(
            id=f"rec-{uuid4().hex[:8]}",
            organization_id=ctx.organization_id,
            kind="RESERVE_SUPPORT",
            alarm_level=alarm,
            title="Сохраните резерв целевым финансированием части расходов",
            purpose="WORKING_CAPITAL",
            suggested_amount=amount,
            suggested_term_months=12,
            gap_days=gap_days,
            payload_json=json.dumps(
                {
                    "reason": {
                        "date": dashboard["forecast"].get("minimumBalanceDate"),
                        "shortfallWithoutInflows": shortfall,
                        "linkedEventIds": linked,
                    },
                    "suggestedAction": "COMPARE_FINANCING_OPTIONS",
                },
                ensure_ascii=False,
            ),
        )
        db.add(rec)
        items.append(_rec_response(rec))

    elif alarm == "READY_FOR_GROWTH":
        rec = FinancingRecommendation(
            id=f"rec-{uuid4().hex[:8]}",
            organization_id=ctx.organization_id,
            kind="GROWTH_OPPORTUNITY",
            alarm_level=alarm,
            title="Можно рассчитать проект развития бизнеса",
            purpose="EQUIPMENT",
            suggested_amount=2_800_000,
            suggested_term_months=36,
            gap_days=0,
            payload_json=json.dumps(
                {
                    "reason": {
                        "date": None,
                        "shortfallWithoutInflows": 0,
                        "linkedEventIds": [],
                        "safeMonthlyPaymentHint": 140_000,
                    },
                    "suggestedAction": "CREATE_DEVELOPMENT_INTENT",
                },
                ensure_ascii=False,
            ),
        )
        db.add(rec)
        items.append(_rec_response(rec))

    db.commit()
    return {"items": items}


def _rec_response(row: FinancingRecommendation) -> dict:
    payload = json.loads(row.payload_json or "{}")
    return {
        "recommendationId": row.id,
        "kind": row.kind,
        "alarmLevel": row.alarm_level,
        "title": row.title,
        "purpose": row.purpose,
        "suggestedAmount": row.suggested_amount,
        "suggestedTermMonths": row.suggested_term_months,
        "reason": payload.get("reason") or {},
        "suggestedAction": payload.get("suggestedAction"),
        "nonFinancialActions": payload.get("nonFinancialActions"),
        "conditional": payload.get("conditional", False),
        "disclaimer": DISCLAIMER,
    }


def create_intent(db: Session, ctx: BankContext, payload: dict) -> dict:
    purpose = payload.get("purpose")
    if not purpose:
        raise _err("INVALID_PURPOSE", "Укажите purpose", ctx)

    requested = payload.get("requestedAmount")
    project_cost = payload.get("projectCost")
    own = payload.get("ownContribution") or 0
    if requested is None and project_cost is not None:
        requested = max(int(project_cost) - int(own), 0)
    if requested is None or int(requested) <= 0:
        raise _err("INVALID_AMOUNT", "Укажите requestedAmount или projectCost", ctx)

    intent = FinancingIntent(
        id=f"intent-{uuid4().hex[:8]}",
        organization_id=ctx.organization_id,
        purpose=str(purpose),
        description=(payload.get("description") or "").strip(),
        requested_amount=int(requested),
        desired_date=payload.get("desiredDate"),
        desired_term_months=payload.get("desiredTermMonths"),
        project_cost=int(project_cost) if project_cost is not None else None,
        own_contribution=int(own) if own else None,
        source="USER",
        status="READY_FOR_SELECTION",
    )
    db.add(intent)
    db.commit()
    return {
        "intentId": intent.id,
        "source": intent.source,
        "status": intent.status,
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
        gap_days = rec.gap_days
        allow_credit = True
    else:
        intent = db.get(FinancingIntent, intent_id)
        if intent is None or intent.organization_id != ctx.organization_id:
            raise _err("INTENT_NOT_FOUND", "Цель финансирования не найдена", ctx, 404)
        purpose = intent.purpose
        amount = intent.requested_amount
        term = intent.desired_term_months or (36 if purpose in {"EQUIPMENT", "EXPANSION"} else 12)
        as_of_str = _as_of(db, ctx.organization_id).isoformat()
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
        # если по purpose пусто — берём весь сегмент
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
