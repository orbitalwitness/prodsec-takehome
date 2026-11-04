from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from quilllane.db.models import Conversation, User


async def create_conversation(session: AsyncSession, user: User) -> Conversation:
    conversation = Conversation(organisation_id=user.organisation_id, created_by_id=user.id)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


async def list_conversations(session: AsyncSession, organisation_id: str) -> list[Conversation]:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.documents))
        .where(Conversation.organisation_id == organisation_id)
        .order_by(Conversation.updated_at.desc())
    )
    return list((await session.execute(stmt)).scalars().all())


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
