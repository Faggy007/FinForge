from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.customer_data import CustomerDataClient
from app.adapters.external_checks import ExternalChecksClient, ExternalServiceError
from app.adapters.product_catalog import ProductCatalogClient, ProductCatalogError
from app.config import settings
from app.db.models import BankAccount, CalendarEvent, FinancingSimulation, LedgerTransaction, LoanApplication
from app.deps import BankContext
from app.services.dashboard_service import build_dashboard, _as_of
from app.services.feed_service import feed_loan_decision, feed_loan_issued, feed_loan_submitted


PRODUCT_NAMES = {
    "OVERDRAFT": "Овердрафт «Экспресс»",
    "REVOLVING_CREDIT_LINE": "Возобновляемая кредитная линия",
    "WORKING_CAPITAL_LOAN": "Оборотный кредит",
    "INVESTMENT_LOAN": "Инвестиционный кредит",
}


def _err(code: str, message: str, ctx: BankContext, status: int = 400, details=None) -> HTTPException:
    return HTTPException(
        status_code=status,
        detail={
            "code": code,
            "message": message,
            "details": details or [],
            "correlationId": ctx.correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
    )


def _get_app(db: Session, ctx: BankContext, application_id: str) -> LoanApplication:
    app = db.get(LoanApplication, application_id)
    if app is None or app.organization_id != ctx.organization_id:
        raise _err("APPLICATION_NOT_FOUND", "Заявка не найдена", ctx, 404)
    return app


def _build_scoring(dscr: float, min_balance: float, avg_income: float, amount: int) -> dict:
    factors = [
        {
            "code": "PAYMENT_DISCIPLINE",
            "name": "Платёжная дисциплина по счетам Альфа-Банка",
            "score": 950,
            "maxScore": 1000,
            "comment": "высокая",
        },
        {
            "code": "REVENUE_STABILITY",
            "name": "Стабильность выручки",
            "score": 880 if avg_income >= 2_000_000 else 720,
            "maxScore": 1000,
            "comment": "стабильно" if avg_income >= 2_000_000 else "умеренно",
        },
        {
            "code": "DSR",
            "name": "Долговая нагрузка с учётом новой заявки",
            "score": 740 if dscr >= 1.0 else 520,
            "maxScore": 1000,
            "comment": "умеренно" if dscr >= 1.0 else "повышенная",
        },
        {
            "code": "LEGAL_CHECKS",
            "name": "Проверка учредителей и директора (ФНС/ФССП)",
            "score": 920,
            "maxScore": 1000,
            "comment": "чисто",
        },
    ]
    if amount > avg_income * 0.5:
        factors[2]["score"] = max(400, factors[2]["score"] - 120)
        factors[2]["comment"] = "нагрузка растёт из‑за суммы заявки"
    if min_balance < -1_500_000:
        factors[1]["score"] = max(500, factors[1]["score"] - 80)

    total = int(sum(f["score"] for f in factors) / len(factors))
    if total >= 850:
        risk_class = "A"
    elif total >= 700:
        risk_class = "B"
    elif total >= 550:
        risk_class = "C"
    else:
        risk_class = "D"
    return {
        "score": total,
        "maxScore": 1000,
        "riskClass": risk_class,
        "factors": factors,
        "note": "Скоринг — оценка риска. Итоговое кредитное решение принимается отдельно.",
    }


def _apply_demo_decision_rules(
    *,
    requested_amount: int,
    product_code: str,
    los_decision: dict,
    scoring: dict,
) -> tuple[str, dict, dict]:
    los_type = (los_decision or {}).get("type") or "APPROVED"
    offer = dict((los_decision or {}).get("offer") or {})
    reasons = list((los_decision or {}).get("reasons") or [])

    express_like = product_code in {"OVERDRAFT", "REVOLVING_CREDIT_LINE", "WORKING_CAPITAL_LOAN"}
    if express_like and requested_amount > 2_000_000:
        status = "REJECTED"
        decision = {
            "type": "REJECTED",
            "scoring": scoring,
            "reasons": [
                "Запрошенная сумма превышает допустимый лимит для экспресс-контура",
                f"Скор {scoring['score']}/1000 (класс {scoring['riskClass']}) недостаточен для суммы "
                f"{requested_amount:,} ₽".replace(",", " "),
            ],
            "offer": None,
        }
        return status, decision, {}

    if express_like and requested_amount > 1_200_000:
        approved = 1_000_000
        status = "APPROVED_WITH_CHANGES"
        offer = {
            **offer,
            "productCode": product_code,
            "approvedAmount": approved,
            "requestedAmount": requested_amount,
            "termMonths": offer.get("termMonths") or 1,
            "annualRate": offer.get("annualRate") or 14.5,
            "changeReason": (
                f"Банк готов предоставить {approved:,} ₽ вместо запрошенных "
                f"{requested_amount:,} ₽ с учётом долговой нагрузки".replace(",", " ")
            ),
        }
        decision = {
            "type": "APPROVED_WITH_CHANGES",
            "scoring": scoring,
            "reasons": [
                "Оценка риска приемлема, но сумма скорректирована правилами банка",
                offer["changeReason"],
            ],
            "offer": offer,
        }
        return status, decision, offer

    status = {
        "APPROVED": "APPROVED",
        "APPROVED_WITH_CHANGES": "APPROVED_WITH_CHANGES",
        "NEED_MORE_DATA": "NEED_MORE_DATA",
        "MANUAL_REVIEW": "MANUAL_REVIEW",
        "REJECTED": "REJECTED",
    }.get(los_type, "APPROVED")

    if status == "APPROVED" and not offer.get("approvedAmount"):
        offer = {
            **offer,
            "productCode": product_code,
            "approvedAmount": requested_amount,
            "requestedAmount": requested_amount,
            "termMonths": offer.get("termMonths") or 1,
            "annualRate": offer.get("annualRate") or 14.5,
        }
    if not reasons:
        reasons = [
            f"Скор {scoring['score']}/1000, класс {scoring['riskClass']}",
            "Проверки компании и БКИ пройдены",
            "Продукт и сумма соответствуют цели финансирования",
        ]
    decision = {
        "type": status if status != "ISSUED" else "APPROVED",
        "scoring": scoring,
        "reasons": reasons,
        "offer": offer if status in {"APPROVED", "APPROVED_WITH_CHANGES"} else None,
    }
    return status, decision, offer if status in {"APPROVED", "APPROVED_WITH_CHANGES"} else {}


def _serialize(app: LoanApplication) -> dict:
    decision = json.loads(app.decision_json or "{}")
    offer = json.loads(app.offer_json or "{}")
    scoring = decision.get("scoring") if isinstance(decision, dict) else None
    steps = [
        {"code": "DRAFT", "status": "DONE" if app.status != "DRAFT" else "CURRENT"},
        {
            "code": "CHECKS",
            "status": "DONE"
            if app.status not in {"DRAFT", "SUBMITTED", "CHECKS_IN_PROGRESS"}
            else ("CURRENT" if app.status in {"SUBMITTED", "CHECKS_IN_PROGRESS"} else "UPCOMING"),
        },
        {
            "code": "DECISION",
            "status": "DONE"
            if app.status in {"APPROVED", "APPROVED_WITH_CHANGES", "REJECTED", "NEED_MORE_DATA", "MANUAL_REVIEW", "ISSUED"}
            else ("CURRENT" if app.status not in {"DRAFT", "SUBMITTED", "CHECKS_IN_PROGRESS"} else "UPCOMING"),
        },
        {
            "code": "OFFER",
            "status": "DONE"
            if app.signed or app.issued
            else ("CURRENT" if app.status in {"APPROVED", "APPROVED_WITH_CHANGES"} else "UPCOMING"),
        },
        {
            "code": "ISSUE",
            "status": "DONE" if app.issued else ("CURRENT" if app.signed else "UPCOMING"),
        },
    ]
    return {
        "applicationId": app.id,
        "id": app.id,
        "status": app.status,
        "source": app.source,
        "productCode": app.product_code,
        "productName": app.product_name,
        "purpose": app.purpose,
        "purposeDescription": app.purpose_description,
        "requestedAmount": app.amount,
        "amount": app.amount,
        "termMonths": app.term_months,
        "termDays": app.term_days,
        "consentAccepted": app.consent_accepted,
        "signed": app.signed,
        "issued": app.issued,
        "steps": steps,
        "scoring": scoring,
        "score": (scoring or {}).get("score"),
        "decision": decision or None,
        "offer": offer or None,
        "externalApplicationId": app.external_application_id,
        "submittedAt": app.submitted_at.isoformat() if app.submitted_at else None,
        "createdAt": app.created_at.isoformat() if app.created_at else None,
        "userAction": _user_action(app),
        "statusMessage": _status_message(app, decision, offer),
    }


def _user_action(app: LoanApplication) -> str | None:
    if app.status == "DRAFT" and not app.consent_accepted:
        return "ACCEPT_CONSENTS"
    if app.status == "DRAFT":
        return "SUBMIT"
    if app.status in {"APPROVED", "APPROVED_WITH_CHANGES"} and not app.signed:
        return "SIGN_OFFER"
    if app.signed and not app.issued:
        return "WAIT_FOR_ISSUE"
    return None


def _status_message(app: LoanApplication, decision: dict, offer: dict) -> str:
    if app.issued:
        return "Лимит открыт, средства доступны"
    if app.signed:
        return "Договор подписан, выполняется выдача"
    if app.status == "APPROVED":
        return "Заявка одобрена, ожидается подписание"
    if app.status == "APPROVED_WITH_CHANGES":
        amount = (offer or {}).get("approvedAmount")
        return f"Одобрено с изменениями: {amount:,} ₽".replace(",", " ") if amount else "Одобрено с изменениями"
    if app.status == "REJECTED":
        reasons = (decision or {}).get("reasons") or []
        return reasons[0] if reasons else "Получен отказ по заявке"
    if app.status == "MANUAL_REVIEW":
        return "Заявка на ручном рассмотрении"
    if app.status == "NEED_MORE_DATA":
        return "Требуются дополнительные документы"
    if app.status in {"SUBMITTED", "CHECKS_IN_PROGRESS"}:
        return "Идут проверки и скоринг"
    return "Черновик заявки"


def create_draft(db: Session, ctx: BankContext, payload: dict) -> dict:
    simulation_id = payload.get("simulationId")
    product_code = payload.get("productCode")
    amount = payload.get("amount") or payload.get("requestedAmount")
    term_months = payload.get("termMonths")
    term_days = payload.get("termDays")
    purpose = payload.get("purpose") or "CASH_GAP"
    purpose_description = payload.get("purposeDescription") or payload.get("description") or ""
    source = payload.get("source") or "EXPRESS"
    quote_id = payload.get("quoteId")
    product_name = payload.get("productName")

    if simulation_id:
        sim = db.get(FinancingSimulation, simulation_id)
        if sim is None or sim.organization_id != ctx.organization_id:
            raise _err("SIMULATION_REQUIRED", "Симуляция не найдена", ctx, 404)
        product_code = sim.product_code
        product_name = sim.product_name
        amount = sim.amount
        term_months = sim.term_months
        quote_id = sim.quote_id
        source = payload.get("source") or "RECOMMENDATION"

    if not product_code:
        product_code = "OVERDRAFT"
    if amount is None:
        amount = 860_000
    amount = int(amount)
    if term_months is None:
        term_months = 1 if product_code == "OVERDRAFT" else 12
    term_months = int(term_months)
    if term_days is None and product_code == "OVERDRAFT":
        term_days = 14

    if not quote_id:
        try:
            quote = ProductCatalogClient().create_quote(
                ctx.user_id,
                ctx.correlation_id,
                organization_id=ctx.organization_id,
                product_code=product_code,
                purpose=purpose,
                requested_amount=amount,
                term_months=max(term_months, 1),
                calculation_date=_as_of(db, ctx.organization_id).isoformat(),
            )
            quote_id = quote.get("quoteId")
        except ProductCatalogError:
            quote_id = f"local-quote-{uuid4().hex[:6]}"

    org = CustomerDataClient().get_organization(
        ctx.organization_id, ctx.user_id, ctx.correlation_id
    )

    app = LoanApplication(
        id=f"app-{uuid4().hex[:8]}",
        organization_id=ctx.organization_id,
        status="DRAFT",
        source=source,
        product_code=product_code,
        product_name=product_name or PRODUCT_NAMES.get(product_code, product_code),
        purpose=purpose,
        purpose_description=purpose_description,
        amount=amount,
        term_months=term_months,
        term_days=term_days,
        quote_id=quote_id,
        simulation_id=simulation_id,
    )
    db.add(app)
    db.commit()
    db.refresh(app)

    return {
        "applicationId": app.id,
        "status": app.status,
        "source": app.source,
        "steps": ["PURPOSE", "PARAMETERS", "COMPANY", "DOCUMENTS_AND_CONSENTS", "REVIEW"],
        "fields": {
            "bankProvided": {
                "editable": False,
                "values": {
                    "organizationName": org.get("fullName") or org.get("shortName"),
                    "inn": org.get("inn"),
                    "kpp": org.get("kpp"),
                    "ogrn": org.get("ogrn"),
                    "industry": (org.get("industry") or {}).get("name"),
                },
            },
            "prefilledEditable": {
                "editable": True,
                "values": {
                    "purpose": app.purpose,
                    "amount": app.amount,
                    "termMonths": app.term_months,
                    "termDays": app.term_days,
                    "productCode": app.product_code,
                    "productName": app.product_name,
                },
            },
            "userRequired": ["purposeDescription"],
        },
        "application": _serialize(app),
    }


def patch_draft(db: Session, ctx: BankContext, application_id: str, payload: dict) -> dict:
    app = _get_app(db, ctx, application_id)
    if app.status != "DRAFT":
        raise _err("FIELD_READ_ONLY", "После отправки заявка не редактируется", ctx, 403)

    if "amount" in payload and payload["amount"] is not None:
        app.amount = int(payload["amount"])
    if "termMonths" in payload and payload["termMonths"] is not None:
        app.term_months = int(payload["termMonths"])
    if "termDays" in payload and payload["termDays"] is not None:
        app.term_days = int(payload["termDays"])
    if "purposeDescription" in payload:
        app.purpose_description = str(payload["purposeDescription"])
    if "purpose" in payload and payload["purpose"]:
        app.purpose = str(payload["purpose"])
    if "productCode" in payload and payload["productCode"]:
        app.product_code = str(payload["productCode"])
        app.product_name = PRODUCT_NAMES.get(app.product_code, app.product_code)

    db.commit()
    db.refresh(app)
    return _serialize(app)


def add_consent(db: Session, ctx: BankContext, application_id: str, payload: dict) -> dict:
    app = _get_app(db, ctx, application_id)
    if not payload.get("accepted"):
        raise _err("CONSENT_REQUIRED", "Необходимо принять согласие", ctx)

    client = ExternalChecksClient()
    try:
        consent = client.register_consent(ctx.user_id, ctx.correlation_id, ctx.organization_id)
    except ExternalServiceError as exc:
        raise _err("EXTERNAL_CHECK_FAILED", str(exc), ctx, 503) from exc

    app.consent_accepted = True
    app.consent_id = consent.get("consentId")
    db.commit()
    return {
        "applicationId": app.id,
        "consentId": app.consent_id,
        "type": payload.get("type") or "CREDIT_BUREAU_REQUEST",
        "accepted": True,
    }


def review_application(db: Session, ctx: BankContext, application_id: str) -> dict:
    app = _get_app(db, ctx, application_id)
    missing = []
    if not app.consent_accepted:
        missing.append({"field": "creditBureauConsent", "reason": "REQUIRED"})
    if not app.amount:
        missing.append({"field": "amount", "reason": "REQUIRED"})

    return {
        "readyToSubmit": len(missing) == 0,
        "missingFields": missing,
        "warnings": ["Условия являются предварительными до рассмотрения заявки"],
        "summary": {
            "productName": app.product_name,
            "amount": app.amount,
            "termMonths": app.term_months,
            "termDays": app.term_days,
            "forecastImpact": "Кассовый разрыв закрывается при одобрении",
        },
    }


def submit_application(db: Session, ctx: BankContext, application_id: str) -> dict:
    app = _get_app(db, ctx, application_id)
    if app.status != "DRAFT":
        return {
            "applicationId": app.id,
            "status": app.status,
            "submittedAt": app.submitted_at.isoformat() if app.submitted_at else None,
            "nextAction": "WAIT_FOR_CHECKS",
            "application": _serialize(app),
        }

    review = review_application(db, ctx, application_id)
    if not review["readyToSubmit"]:
        raise _err(
            "APPLICATION_NOT_READY",
            "Заявка не готова к отправке",
            ctx,
            details=review["missingFields"],
        )

    org = CustomerDataClient().get_organization(
        ctx.organization_id, ctx.user_id, ctx.correlation_id
    )
    dashboard = build_dashboard(db, ctx, forecast_days=60)
    analytics = dashboard.get("analytics") or {}
    client = ExternalChecksClient()

    app.status = "CHECKS_IN_PROGRESS"
    app.submitted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()

    try:
        check = client.start_company_check(
            ctx.user_id,
            ctx.correlation_id,
            organization_id=ctx.organization_id,
            inn=org.get("inn") or "5401234567",
            ogrn=org.get("ogrn") or "1235400000001",
            application_id=app.id,
        )
        check_id = check["checkId"]
        time.sleep(0.05)
        check_result = client.get_company_check(ctx.user_id, ctx.correlation_id, check_id)
        app.company_check_id = check_result.get("checkId") or check_id

        bureau = client.start_bureau_report(
            ctx.user_id,
            ctx.correlation_id,
            inn=org.get("inn") or "5401234567",
            ogrn=org.get("ogrn") or "1235400000001",
            full_name=org.get("fullName") or "ООО",
            consent_id=app.consent_id or "",
            application_id=app.id,
        )
        request_id = bureau["requestId"]
        time.sleep(0.05)
        bureau_result = client.get_bureau_report(ctx.user_id, ctx.correlation_id, request_id)
        app.bureau_report_id = bureau_result.get("requestId") or request_id

        avg_income = float(analytics.get("averageIncome") or 3_800_000)
        avg_expense = float(analytics.get("averageExpense") or 3_500_000)
        min_balance = float(dashboard["forecast"].get("minimumBalance") or 0)
        dscr = round(avg_income / max(avg_expense, 1), 2)

        existing_debt = sum(
            e.amount for e in db.scalars(
                select(CalendarEvent)
                .where(CalendarEvent.organization_id == ctx.organization_id)
                .where(CalendarEvent.category == "LOAN_PAYMENT")
            )
        ) or 40000

        loan_payload = {
            "applicationId": app.id,
            "organization": {
                "organizationId": ctx.organization_id,
                "inn": org.get("inn") or "5401234567",
                "ogrn": org.get("ogrn") or "1235400000001",
            },
            "request": {
                "productCode": app.product_code,
                "quoteId": app.quote_id or f"quote-{app.id}",
                "purpose": app.purpose,
                "amount": app.amount,
                "termMonths": max(app.term_months, 1),
            },
            "financialSnapshot": {
                "snapshotId": f"snap-{app.id}",
                "averageMonthlyRevenue": avg_income,
                "averageMonthlyExpenses": avg_expense,
                "existingMonthlyDebtPayments": existing_debt,
                "debtServiceCoverageRatio": dscr,
                "projectedMinimumBalance": min_balance,
            },
            "externalChecks": {
                "creditBureauReportId": app.bureau_report_id,
                "companyCheckId": app.company_check_id,
            },
            "stressTests": [
                {
                    "scenario": "REVENUE_MINUS_20",
                    "debtServiceCoverageRatio": max(dscr - 0.2, 0.5),
                    "minimumBalance": min_balance - app.amount * 0.1,
                }
            ],
            "consentIds": [app.consent_id],
        }
        accepted = client.submit_loan_application(
            ctx.user_id, ctx.correlation_id, loan_payload
        )
        external_id = accepted["externalApplicationId"]
        app.external_application_id = external_id
        time.sleep(0.05)
        decision_payload = client.get_loan_application(
            ctx.user_id, ctx.correlation_id, external_id
        )
    except ExternalServiceError as exc:
        app.status = "SUBMITTED"
        db.commit()
        raise _err("LOAN_ORIGINATION_UNAVAILABLE", str(exc), ctx, 503) from exc

    los_decision = decision_payload.get("decision") or {}
    scoring = _build_scoring(dscr, min_balance, avg_income, app.amount)
    status, decision, offer = _apply_demo_decision_rules(
        requested_amount=app.amount,
        product_code=app.product_code,
        los_decision=los_decision,
        scoring=scoring,
    )
    app.status = status
    app.decision_json = json.dumps(decision, ensure_ascii=False)
    app.offer_json = json.dumps(offer, ensure_ascii=False)
    feed_loan_submitted(db, ctx.organization_id, app)
    feed_loan_decision(db, ctx.organization_id, app)
    db.commit()
    db.refresh(app)

    return {
        "applicationId": app.id,
        "status": app.status,
        "submittedAt": app.submitted_at.isoformat() if app.submitted_at else None,
        "nextAction": "WAIT_FOR_CHECKS" if app.status in {"SUBMITTED", "CHECKS_IN_PROGRESS"} else _user_action(app),
        "application": _serialize(app),
    }


def get_application(db: Session, ctx: BankContext, application_id: str) -> dict:
    app = _get_app(db, ctx, application_id)
    if app.external_application_id and app.status in {"SUBMITTED", "CHECKS_IN_PROGRESS"}:
        try:
            decision_payload = ExternalChecksClient().get_loan_application(
                ctx.user_id, ctx.correlation_id, app.external_application_id
            )
            los_decision = decision_payload.get("decision") or {}
            existing = json.loads(app.decision_json or "{}")
            scoring = existing.get("scoring") or _build_scoring(1.0, 0, 3_800_000, app.amount)
            status, decision, offer = _apply_demo_decision_rules(
                requested_amount=app.amount,
                product_code=app.product_code,
                los_decision=los_decision,
                scoring=scoring,
            )
            app.decision_json = json.dumps(decision, ensure_ascii=False)
            app.offer_json = json.dumps(offer, ensure_ascii=False)
            app.status = status
            db.commit()
            db.refresh(app)
        except ExternalServiceError:
            pass
    return _serialize(app)


def sign_application(db: Session, ctx: BankContext, application_id: str) -> dict:
    app = _get_app(db, ctx, application_id)
    if app.status not in {"APPROVED", "APPROVED_WITH_CHANGES"}:
        raise _err("APPLICATION_NOT_READY", "Подписание доступно только после одобрения", ctx)
    if not app.external_application_id:
        raise _err("EXTERNAL_APPLICATION_MISSING", "Заявка не зарегистрирована в банке", ctx, 409)
    client = ExternalChecksClient()
    try:
        client.sign_loan_application(ctx.user_id, ctx.correlation_id, app.external_application_id)
        issuance = client.issue_loan_application(ctx.user_id, ctx.correlation_id, app.external_application_id)
    except ExternalServiceError as exc:
        raise _err("LOAN_ISSUE_FAILED", str(exc), ctx, 503) from exc

    offer = json.loads(app.offer_json or "{}")
    issued_amount = int(issuance.get("issuedAmount") or offer.get("approvedAmount") or app.amount)
    account = db.scalar(
        select(BankAccount)
        .where(BankAccount.organization_id == ctx.organization_id)
        .where(BankAccount.is_primary.is_(True))
        .limit(1)
    )
    if account is None:
        raise _err("ACCOUNT_NOT_FOUND", "Основной счёт для зачисления не найден", ctx, 409)

    transaction_id = str(issuance.get("transactionId") or f"loan-disbursement-{app.id}")
    if db.get(LedgerTransaction, transaction_id) is None:
        db.add(LedgerTransaction(
            id=transaction_id, organization_id=ctx.organization_id, account_id=account.id,
            booking_date=_as_of(db, ctx.organization_id).isoformat(), direction="CREDIT", amount=issued_amount,
            currency="RUB", title=f"Выдача: {app.product_name}",
            counterparty_name="АО Альфа-Банк", category="LOAN_DISBURSEMENT",
            source="BANK_PRODUCT",
        ))
        account.balance_available += issued_amount
        account.balance_current += issued_amount

    for payment in issuance.get("paymentSchedule") or []:
        event_id = f"loan-{app.id}-payment-{payment['number']}"
        if db.get(CalendarEvent, event_id) is not None:
            continue
        db.add(CalendarEvent(
            id=event_id, organization_id=ctx.organization_id, date=str(payment["date"]),
            type="EXPENSE", title=f"Платёж по {app.product_name}", amount=int(payment["amount"]),
            currency="RUB", category="LOAN_PAYMENT", source="BANK_PRODUCT",
            financial_layer="POTENTIAL_EXPENSE", requirement="MANDATORY", flexibility="FIXED",
            match_status="POTENTIAL", matched_amount=0, recurrence_template_id=app.id,
            counterparty_name="АО Альфа-Банк",
        ))

    app.signed = True
    app.issued = True
    app.status = "ISSUED"
    feed_loan_issued(db, ctx.organization_id, app, issued_amount)
    db.commit()
    db.refresh(app)
    return {
        "applicationId": app.id,
        "status": app.status,
        "signed": True,
        "issued": True,
        "issuance": issuance,
        "application": _serialize(app),
    }


def _cancel_application_side_effects(db: Session, ctx: BankContext, app: LoanApplication) -> None:
    """Снимает выдачу с баланса/выписки и график платежей по отменённой заявке."""
    offer = json.loads(app.offer_json or "{}")
    issued_amount = int(offer.get("approvedAmount") or app.amount or 0)

    txn_id = f"loan-disbursement-{app.id}"
    txn = db.get(LedgerTransaction, txn_id)
    if txn is not None:
        issued_amount = int(txn.amount or issued_amount)
        account = db.get(BankAccount, txn.account_id) if txn.account_id else None
        if account is not None and app.issued:
            account.balance_available = max(0, int(account.balance_available) - issued_amount)
            account.balance_current = max(0, int(account.balance_current) - issued_amount)
        db.delete(txn)
    elif app.issued and issued_amount > 0:
        account = db.scalar(
            select(BankAccount)
            .where(BankAccount.organization_id == ctx.organization_id)
            .where(BankAccount.is_primary.is_(True))
            .limit(1)
        )
        if account is not None:
            account.balance_available = max(0, int(account.balance_available) - issued_amount)
            account.balance_current = max(0, int(account.balance_current) - issued_amount)

    for row in list(
        db.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.organization_id == ctx.organization_id)
            .where(CalendarEvent.id.like(f"loan-{app.id}-%"))
        )
    ):
        db.delete(row)


def cancel_open_applications(db: Session, ctx: BankContext) -> int:
    """Отменяет все незакрытые заявки организации (для перезапуска демо-конвейера)."""
    apps = list(
        db.scalars(
            select(LoanApplication).where(LoanApplication.organization_id == ctx.organization_id)
        )
    )
    cancelled = 0
    for app in apps:
        if app.status == "CANCELLED":
            continue
        _cancel_application_side_effects(db, ctx, app)
        app.status = "CANCELLED"
        app.issued = False
        app.signed = False
        cancelled += 1
    if cancelled:
        db.commit()
    return cancelled


def restart_express_simulation(db: Session, ctx: BankContext, payload: dict | None = None) -> dict:
    """Полный сброс конвейера и новая заявка на текущую сумму слайдера."""
    payload = payload or {}
    amount = int(payload.get("amount") or 860_000)
    term_days = int(payload.get("termDays") or 30)
    term_months = int(payload.get("termMonths") or 1)
    product_code = str(payload.get("productCode") or "OVERDRAFT")

    cancelled = cancel_open_applications(db, ctx)

    draft = create_draft(
        db,
        ctx,
        {
            "productCode": product_code,
            "productName": PRODUCT_NAMES.get(product_code, product_code),
            "amount": amount,
            "termMonths": term_months,
            "termDays": term_days,
            "purpose": payload.get("purpose") or "CASH_GAP",
            "purposeDescription": payload.get("description")
            or "Покрытие кассового разрыва (перезапуск симуляции)",
            "source": payload.get("source") or "EXPRESS_RESTART",
        },
    )
    application_id = draft["applicationId"]
    add_consent(db, ctx, application_id, {"accepted": True, "type": "CREDIT_BUREAU_REQUEST"})
    result = submit_application(db, ctx, application_id)
    result["cancelledApplications"] = cancelled
    result["restarted"] = True
    return result


def get_active_application(db: Session, ctx: BankContext) -> dict:
    rows = list(
        db.scalars(
            select(LoanApplication)
            .where(LoanApplication.organization_id == ctx.organization_id)
            .where(LoanApplication.status.notin_(["CANCELLED"]))
            .order_by(LoanApplication.created_at.desc())
            .limit(20)
        )
    )
    if not rows:
        return {"application": None}
    priority = {
        "ISSUED": 0,
        "APPROVED": 1,
        "APPROVED_WITH_CHANGES": 1,
        "MANUAL_REVIEW": 2,
        "NEED_MORE_DATA": 2,
        "SUBMITTED": 3,
        "CHECKS_IN_PROGRESS": 3,
        "DRAFT": 4,
        "REJECTED": 5,
    }
    row = sorted(rows, key=lambda r: (priority.get(r.status, 9), -r.created_at.timestamp()))[0]
    data = _serialize(row)
    return {
        "application": {
            "id": data["applicationId"],
            "productName": data["productName"],
            "productCode": data["productCode"],
            "requestedAmount": data["requestedAmount"],
            "termMonths": data["termMonths"],
            "termDays": data.get("termDays"),
            "status": data["status"],
            "currentStep": next(
                (i for i, s in enumerate(data["steps"]) if s["status"] == "CURRENT"),
                len(data["steps"]) - 1,
            ),
            "steps": data["steps"],
            "userAction": data["userAction"],
            "statusMessage": data["statusMessage"],
            "scoring": data.get("scoring"),
            "score": data.get("score"),
            "decision": data.get("decision"),
            "offer": data["offer"],
            "signed": data["signed"],
            "issued": data["issued"],
        }
    }
