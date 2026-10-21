from dataclasses import dataclass
from typing import Annotated
from uuid import uuid4

from fastapi import Header


@dataclass(frozen=True)
class BankContext:
    user_id: str
    organization_id: str
    session_id: str
    correlation_id: str
    roles: tuple[str, ...] = ("LEGAL_REPRESENTATIVE",)


def get_bank_context(
    x_user_id: Annotated[str | None, Header()] = None,
    x_organization_id: Annotated[str | None, Header()] = None,
    x_session_id: Annotated[str | None, Header()] = None,
    x_correlation_id: Annotated[str | None, Header()] = None,
) -> BankContext:
    from app.config import settings

    return BankContext(
        user_id=x_user_id or settings.default_user_id,
        organization_id=x_organization_id or settings.default_organization_id,
        session_id=x_session_id or settings.default_session_id,
        correlation_id=x_correlation_id or str(uuid4()),
    )
