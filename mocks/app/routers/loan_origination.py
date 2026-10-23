from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import verify_service_token
from app.models import LoanApplicationRequest
from app.state import store


router = APIRouter(
    prefix="/internal/loan-origination/v1",
    tags=["5. Loan Origination Mock"],
    dependencies=[Depends(verify_service_token)],
)


@router.post("/applications", status_code=202)
async def create_application(request: LoanApplicationRequest) -> dict:
    if request.externalChecks.creditBureauReportId not in store.credit_reports or request.externalChecks.companyCheckId not in store.company_checks:
        raise HTTPException(status_code=422, detail={"code": "CHECKS_NOT_COMPLETED"})
    external_id = store.new_id("loan")
    scenario = store.scenario
    decision_type = scenario["decision"]
    status = {"APPROVED": "OFFER_PREPARED", "APPROVED_WITH_CHANGES": "OFFER_PREPARED", "NEED_MORE_DATA": "NEED_MORE_DATA", "MANUAL_REVIEW": "MANUAL_REVIEW", "REJECTED": "REJECTED"}[decision_type]
    messages = {
        "APPROVED": ["Финансирование одобрено на запрошенных условиях"],
        "APPROVED_WITH_CHANGES": ["Одобрена меньшая сумма с учетом денежного потока"],
        "NEED_MORE_DATA": ["Загрузите договор или счет, подтверждающий цель финансирования"],
        "MANUAL_REVIEW": ["Заявка передана кредитному эксперту"],
        "REJECTED": ["Финансирование недоступно из-за выявленных факторов риска"],
    }
    application = {
        "externalApplicationId": external_id,
        "status": "RECEIVED",
        "polls": 0,
        "result": {
            "externalApplicationId": external_id,
            "status": status,
            "decision": {
                "type": decision_type,
                "decisionAt": store.now(),
                "score": 84 if decision_type == "APPROVED" else 63 if decision_type != "REJECTED" else 28,
                "riskLevel": scenario["companyRisk"],
                "offer": None if scenario["approvedAmount"] == 0 else {"productCode": request.request.productCode, "approvedAmount": min(scenario["approvedAmount"], request.request.amount), "termMonths": request.request.termMonths, "annualRate": 23.4 if decision_type == "APPROVED" else 24.1, "validUntil": "2026-11-04T23:59:59+07:00"},
                "reasonCodes": [decision_type],
                "customerMessages": messages[decision_type],
            },
        },
    }
    store.loan_applications[external_id] = application
    store.log("Loan Origination", "POST", "/applications", 202, "Заявка принята в конвейер")
    return {"externalApplicationId": external_id, "status": "RECEIVED", "statusUrl": f"/internal/loan-origination/v1/applications/{external_id}"}


@router.get("/applications/{external_application_id}")
async def get_application(external_application_id: str) -> dict:
    item = store.loan_applications.get(external_application_id)
    if not item:
        raise HTTPException(status_code=404, detail={"code": "APPLICATION_NOT_FOUND"})
    item["polls"] += 1
    store.log("Loan Origination", "GET", f"/applications/{external_application_id}", 200, f"Решение: {item['result']['decision']['type']}")
    return item["result"]


@router.post("/applications/{external_application_id}/sign")
async def sign_application(external_application_id: str) -> dict:
    item = store.loan_applications.get(external_application_id)
    if not item:
        raise HTTPException(status_code=404, detail={"code": "APPLICATION_NOT_FOUND"})
    if item["result"]["status"] != "OFFER_PREPARED":
        raise HTTPException(status_code=409, detail={"code": "OFFER_NOT_READY"})
    item["result"]["status"] = "SIGNED"
    store.log("Loan Origination", "POST", f"/applications/{external_application_id}/sign", 200, "Оферта подписана")
    return {"externalApplicationId": external_application_id, "status": "SIGNED", "signedAt": store.now()}


@router.post("/applications/{external_application_id}/issue")
async def issue_application(external_application_id: str) -> dict:
    item = store.loan_applications.get(external_application_id)
    if not item:
        raise HTTPException(status_code=404, detail={"code": "APPLICATION_NOT_FOUND"})
    if item["result"]["status"] not in {"SIGNED", "ISSUED"}:
        raise HTTPException(status_code=409, detail={"code": "APPLICATION_NOT_SIGNED"})
    offer = item["result"]["decision"].get("offer") or {}
    amount = int(offer.get("approvedAmount") or 0)
    term = max(int(offer.get("termMonths") or 1), 1)
    monthly = max(round(amount / term + amount * float(offer.get("annualRate") or 23.4) / 100 / 12), 1)
    item["result"]["status"] = "ISSUED"
    result = {
        "externalApplicationId": external_application_id,
        "status": "ISSUED",
        "issuedAmount": amount,
        "bookingDate": "2026-10-23",
        "transactionId": f"loan-disbursement-{external_application_id}",
        "paymentSchedule": [
            {"number": number, "date": f"2026-{11 + number - 1:02d}-23" if number <= 2 else f"2027-{number - 2:02d}-23", "amount": monthly}
            for number in range(1, min(term, 12) + 1)
        ],
    }
    store.log("Loan Origination", "POST", f"/applications/{external_application_id}/issue", 200, f"Выдано {amount} RUB")
    return result

