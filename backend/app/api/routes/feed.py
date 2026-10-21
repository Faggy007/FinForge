from typing import Annotated

from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import FeedEvent
from app.db.session import get_db
from app.deps import BankContext, get_bank_context

router = APIRouter(tags=["feed"])
NOVOSIBIRSK = timezone(timedelta(hours=7))


@router.get("/feed")
def get_feed(
    ctx: Annotated[BankContext, Depends(get_bank_context)],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=50)] = 5,
):
    rows = list(
        db.scalars(
            select(FeedEvent)
            .where(FeedEvent.organization_id == ctx.organization_id)
            .order_by(FeedEvent.created_at.desc())
            .limit(limit)
        )
    )
    unread = db.scalars(
        select(FeedEvent).where(
            FeedEvent.organization_id == ctx.organization_id,
            FeedEvent.is_read.is_(False),
        )
    ).all()

    return {
        "items": [
            {
                "id": row.id,
                "type": row.type,
                "title": row.title,
                "description": row.description,
                "createdAt": row.created_at.replace(tzinfo=NOVOSIBIRSK).isoformat(),
                "requiresAction": row.requires_action,
                "target": {
                    "type": row.target_type,
                    "id": row.target_id,
                }
                if row.target_type
                else None,
            }
            for row in rows
        ],
        "unreadCount": len(list(unread)),
    }
