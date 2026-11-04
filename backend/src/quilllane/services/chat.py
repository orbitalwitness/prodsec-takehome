from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import Conversation, Message, User
from quilllane.services.agent import reply
from quilllane.services.document import document_for_conversation


async def history_for(session: AsyncSession, conversation_id: str) -> list[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def send_message(
    session: AsyncSession, user: User, conversation: Conversation, content: str
) -> Message:
    history = await history_for(session, conversation.id)
    document = await document_for_conversation(session, conversation.id)
    session.add(Message(conversation_id=conversation.id, role="user", content=content))
    await session.commit()

    answer = await reply(
        session,
        user,
        conversation,
        content,
        document.extracted_text if document else None,
        history,
    )

    message = Message(conversation_id=conversation.id, role="assistant", content=answer)
    session.add(message)
    await session.commit()
    await session.refresh(message)
    return message
