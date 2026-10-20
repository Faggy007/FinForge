from fastapi import APIRouter

router = APIRouter(prefix="/applications")


@router.get("")
def list_applications():
    return {"items": []}


@router.post("")
def create_application(payload: dict):
    return {"id": "app-draft", "status": "DRAFT", "payload": payload}


@router.get("/{application_id}")
def get_application(application_id: str):
    return {"id": application_id, "status": "DRAFT"}


@router.post("/{application_id}/submit")
def submit_application(application_id: str):
    """Оркестрация: enrich → score → decision (через mocks)."""
    return {"id": application_id, "status": "SUBMITTED"}
