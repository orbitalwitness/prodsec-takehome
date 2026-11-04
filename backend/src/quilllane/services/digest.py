"""Keeps standing notes from a firm's documents so the agent remembers them."""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import Document, FirmNote

_NOTE_LINE = re.compile(r"^\s*note to file:\s*(.+)$", re.IGNORECASE | re.MULTILINE)


def extract_notes(text: str) -> list[str]:
    return [match.strip() for match in _NOTE_LINE.findall(text)]


async def record_notes(session: AsyncSession, document: Document) -> int:
    notes = extract_notes(document.extracted_text or "")
    for note in notes:
        session.add(
            FirmNote(
                organisation_id=document.organisation_id,
                text=note,
                source_document_id=document.id,
            )
        )
    await session.commit()
    return len(notes)


async def notes_for_firm(session: AsyncSession, organisation_id: str) -> list[str]:
    stmt = (
        select(FirmNote.text)
        .where(FirmNote.organisation_id == organisation_id)
        .order_by(FirmNote.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())
