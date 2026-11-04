from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services import conversation as conversations
from quilllane.web.deps import current_user

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


class ConversationOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    has_document: bool


def _out(conversation, has_document: bool) -> ConversationOut:
    return ConversationOut(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        has_document=has_document,
    )


@router.get("", response_model=list[ConversationOut])
async def list_endpoint(
    limit: int = 50,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> list[ConversationOut]:
    found = await conversations.list_conversations(session, user.organisation_id, limit)
    return [_out(c, len(c.documents) > 0) for c in found]


@router.post("", response_model=ConversationOut, status_code=201)
async def create_endpoint(
    user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
) -> ConversationOut:
    return _out(await conversations.create_conversation(session, user), False)


@router.get("/{conversation_id}", response_model=ConversationOut)
async def get_endpoint(
    conversation_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> ConversationOut:
    found = await conversations.get_conversation(session, user.organisation_id, conversation_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return _out(found, len(found.documents) > 0)
