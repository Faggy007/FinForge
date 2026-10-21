from fastapi import APIRouter, HTTPException

from app.models import ConsentCreate, ScenarioActivation
from app.state import SCENARIOS, store


router = APIRouter(prefix="/mock-admin/v1", tags=["Mock administration"])


@router.get("/scenarios")
async def list_scenarios() -> dict:
    return {
        "activeScenario": store.active_scenario,
        "scenarios": [{"id": key, **value} for key, value in SCENARIOS.items()],
    }


@router.post("/scenarios/activate")
async def activate_scenario(request: ScenarioActivation) -> dict:
    if request.scenarioId not in SCENARIOS:
        raise HTTPException(status_code=404, detail={"code": "SCENARIO_NOT_FOUND"})
    store.activate(request.scenarioId)
    return {"activeScenario": store.active_scenario, "scenario": store.scenario}


@router.post("/consents", status_code=201)
async def register_test_consent(request: ConsentCreate) -> dict:
    if not request.accepted:
        raise HTTPException(status_code=422, detail={"code": "CONSENT_NOT_ACCEPTED"})
    consent_id = store.new_id("consent")
    consent = {
        "consentId": consent_id,
        "type": "CREDIT_HISTORY_REQUEST",
        "organizationId": request.organizationId,
        "purpose": "CREDIT_APPLICATION",
        "acceptedAt": store.now(),
        "documentVersion": "1.0",
        "confirmationMethod": "SMS_OTP",
    }
    store.consents[consent_id] = consent
    store.log("Mock Admin", "POST", "/consents", 201, "Тестовое согласие зарегистрировано")
    return consent


@router.get("/state")
async def get_state() -> dict:
    return store.snapshot()


@router.post("/reset")
async def reset() -> dict:
    store.reset()
    return {"status": "RESET", "activeScenario": store.active_scenario}

