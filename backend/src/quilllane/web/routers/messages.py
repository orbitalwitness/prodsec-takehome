from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services.chat import history_for, send_message
from quilllane.services.conversation import get_conversation
from quilllane.web.deps import current_user

router = APIRouter(prefix="/api/conversations/{conversation_id}/messages", tags=["messages"])


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    content: str


@router.get("", response_model=list[MessageOut])
async def list_endpoint(
    conversation_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    found = await get_conversation(session, user.organisation_id, conversation_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return await history_for(session, found.id)


@router.post("", response_model=MessageOut)
async def create_endpoint(
    conversation_id: str,
    body: MessageCreate,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    found = await get_conversation(session, user.organisation_id, conversation_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return await send_message(session, user, found, body.content)
