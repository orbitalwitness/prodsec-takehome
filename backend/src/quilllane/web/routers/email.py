from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import OutboundEmail
from quilllane.db.session import get_session
from quilllane.services.email import process_inbound, verify_signature

router = APIRouter(tags=["email"])


class InboundEmail(BaseModel):
    """The event the mail provider posts for each inbound email."""

    sender: str
    recipient: str
    subject: str = ""
    body: str
    dkim: str = "none"
    spf: str = "none"
    dmarc: str = "none"


@router.post("/api/email/inbound", status_code=202)
async def inbound_endpoint(
    request: Request,
    x_mail_signature: str = Header(default=""),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    raw = await request.body()
    if not verify_signature(raw, x_mail_signature):
        raise HTTPException(status_code=401, detail="Bad signature")
    event = InboundEmail.model_validate_json(raw)
    await process_inbound(session, event.sender, event.recipient, event.subject, event.body)
    return {"status": "accepted"}


@router.get("/dev/outbox", tags=["local only"])
async def outbox_endpoint(session: AsyncSession = Depends(get_session)) -> list[dict[str, str]]:
    """Local stand-in for the mail provider: shows what would have been sent."""
    stmt = select(OutboundEmail).order_by(OutboundEmail.created_at.desc())
    return [
        {"to": e.recipient, "reply_to": e.reply_to, "subject": e.subject, "body": e.body}
        for e in (await session.execute(stmt)).scalars().all()
    ]
