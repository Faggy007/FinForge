from fastapi import APIRouter

router = APIRouter(prefix="/recommendations")


@router.post("/stability")
def recommend_stability(payload: dict):
    """Варианты закрытия кассового разрыва."""
    return {"scenario": "stability", "status": "not_implemented", "options": []}


@router.post("/development")
def recommend_development(payload: dict):
    """Варианты под цель развития + окупаемость / stress."""
    return {"scenario": "development", "status": "not_implemented", "options": []}
