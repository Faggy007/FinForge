from typing import Annotated

from fastapi import APIRouter, Depends

from app.deps import BankContext, get_bank_context

router = APIRouter(prefix="/credit-applications", tags=["credit-applications"])


@router.get("/active")
def get_active_application(ctx: Annotated[BankContext, Depends(get_bank_context)]):
    _ = ctx
    return {"application": None}
