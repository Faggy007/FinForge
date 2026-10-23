from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import verify_service_token
from app.models import CompanyCheckRequest
from app.state import store


router = APIRouter(
    prefix="/internal/company-verification/v1",
    tags=["3. Company Verification Mock"],
    dependencies=[Depends(verify_service_token)],
)


@router.post("/checks", status_code=202)
async def create_check(request: CompanyCheckRequest) -> dict:
    check_id = store.new_id("check")
    scenario = store.scenario
    blocking = ["BANKRUPTCY_INDICATOR"] if scenario["legalBlock"] else []
    store.company_checks[check_id] = {
        "checkId": check_id,
        "status": "PROCESSING",
        "polls": 0,
        "applicationId": request.applicationId,
        "result": {
            "checkId": check_id,
            "status": "COMPLETED",
            "completedAt": store.now(),
            "sources": [
                {"source": "EGRUL", "asOf": "2026-10-20", "status": "SUCCESS", "data": {"legalStatus": "ACTIVE", "registrationDataReliable": True}},
                {"source": "FSSP", "asOf": "2026-10-21", "status": "SUCCESS", "data": {"proceedingsCount": 0, "totalAmount": 0}},
                {"source": "ARBITRATION", "asOf": "2026-10-21", "status": "SUCCESS", "data": {"activeCases": 1, "defendantClaimAmount": 0}},
            ],
            "riskAssessment": {"riskLevel": scenario["companyRisk"], "blockingFactors": blocking, "warnings": [] if not blocking else ["Обнаружен признак банкротства"]},
        },
    }
    store.log("Company Verification", "POST", "/checks", 202, "Проверка запущена")
    return {"checkId": check_id, "status": "PROCESSING", "statusUrl": f"/internal/company-verification/v1/checks/{check_id}"}


@router.get("/checks/{check_id}")
async def get_check(check_id: str) -> dict:
    item = store.company_checks.get(check_id)
    if not item:
        raise HTTPException(status_code=404, detail={"code": "CHECK_NOT_FOUND"})
    item["polls"] += 1
    if item["polls"] >= 1:
        item["status"] = "COMPLETED"
        store.log("Company Verification", "GET", f"/checks/{check_id}", 200, "Проверка завершена")
        return item["result"]
    return {"checkId": check_id, "status": "PROCESSING"}

