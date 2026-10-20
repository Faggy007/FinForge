from fastapi import APIRouter

router = APIRouter(prefix="/cabinet")


@router.get("/overview")
def get_overview(company_id: str = "demo-healthy"):
    """Сводка по компании + события ленты. Пока заглушка."""
    return {
        "company_id": company_id,
        "status": "not_implemented",
        "events": [],
    }
