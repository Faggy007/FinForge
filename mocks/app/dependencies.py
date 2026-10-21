from typing import Annotated

from fastapi import Header, HTTPException


async def verify_service_token(
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    if authorization != "Bearer demo-service-token":
        raise HTTPException(status_code=401, detail={
            "code": "UNAUTHORIZED",
            "message": "Expected demo service token",
        })


async def correlation_id(
    x_correlation_id: Annotated[str | None, Header()] = None,
) -> str:
    return x_correlation_id or "demo-correlation-id"

