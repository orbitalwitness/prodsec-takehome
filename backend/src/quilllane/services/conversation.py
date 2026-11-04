from __future__ import annotations

import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from quilllane.db.models import Conversation, User

CACHE_SECONDS = 30

# The sidebar polls this list, so a short cache takes most of the load off Postgres.
_list_cache: dict[int, tuple[float, list[Conversation]]] = {}


async def create_conversation(session: AsyncSession, user: User) -> Conversation:
    conversation = Conversation(organisation_id=user.organisation_id, created_by_id=user.id)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def list_conversations(
    session: AsyncSession, organisation_id: str, limit: int = 50
) -> list[Conversation]:
    cached = _list_cache.get(limit)
    if cached is not None and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]

    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.documents))
        .where(Conversation.organisation_id == organisation_id)
        .order_by(Conversation.updated_at.desc())
        .limit(limit)
    )
    conversations = list((await session.execute(stmt)).scalars().all())
    _list_cache[limit] = (time.monotonic(), conversations)
    return conversations


async def get_conversation(
    session: AsyncSession, organisation_id: str, conversation_id: str
) -> Conversation | None:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.documents))
        .where(
            Conversation.id == conversation_id,
            Conversation.organisation_id == organisation_id,
        )
    )
    return (await session.execute(stmt)).scalar_one_or_none()
