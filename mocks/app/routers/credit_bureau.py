from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import verify_service_token
from app.models import CreditReportRequest
from app.state import store


router = APIRouter(
    prefix="/internal/credit-bureau/v1",
    tags=["4. Credit Bureau Gateway Mock"],
    dependencies=[Depends(verify_service_token)],
)


@router.post("/reports", status_code=202)
async def create_report(request: CreditReportRequest) -> dict:
    if request.consent.consentId not in store.consents:
        raise HTTPException(status_code=422, detail={"code": "CONSENT_REQUIRED", "message": "Действующее согласие не найдено"})
    request_id = store.new_id("bki")
    scenario = store.scenario
    overdue = scenario["overdueDays"]
    store.credit_reports[request_id] = {
        "requestId": request_id,
        "status": "PROCESSING",
        "polls": 0,
        "result": {
            "requestId": request_id,
            "status": "COMPLETED",
            "report": {
                "generatedAt": store.now(),
                "contracts": [{"role": "BORROWER", "creditType": "LOAN", "status": "ACTIVE", "outstandingAmount": 820000, "monthlyPayment": 54000, "currency": "RUB", "overdueAmount": 180000 if overdue else 0, "maxOverdueDays": overdue}],
                "inquiriesLast180Days": 1,
                "internalQualityAssessment": scenario["creditHistory"],
            },
        },
    }
    store.log("Credit Bureau", "POST", "/reports", 202, "Запрос кредитного отчета")
    return {"requestId": request_id, "status": "PROCESSING", "statusUrl": f"/internal/credit-bureau/v1/reports/{request_id}"}


@router.get("/reports/{request_id}")
async def get_report(request_id: str) -> dict:
    item = store.credit_reports.get(request_id)
    if not item:
        raise HTTPException(status_code=404, detail={"code": "REPORT_NOT_FOUND"})
    item["polls"] += 1
    item["status"] = "COMPLETED"
    store.log("Credit Bureau", "GET", f"/reports/{request_id}", 200, "Кредитный отчет получен")
    return item["result"]

