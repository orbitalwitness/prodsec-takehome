from __future__ import annotations

import os
import uuid

import pymupdf
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.config import settings
from quilllane.db.models import Conversation, Document
from quilllane.services.digest import record_notes

logger = structlog.get_logger()


def extract_text(content: bytes) -> tuple[str, int]:
    doc = pymupdf.open(stream=content, filetype="pdf")
    pages = [
        f"--- Page {number + 1} ---\n{page.get_text()}"  # type: ignore[attr-defined]
        for number, page in enumerate(doc)
    ]
    count = len(doc)
    doc.close()
    return "\n\n".join(pages), count


async def add_document(
    session: AsyncSession, conversation: Conversation, filename: str, content: bytes
) -> Document:
    if len(content) > settings.max_upload_size:
        raise ValueError("File too large. The limit is 25 MB.")
    if not content.startswith(b"%PDF"):
        raise ValueError("Only PDF files are supported.")

    # The stored name never includes the uploaded filename.
    file_path = os.path.join(settings.upload_dir, f"{uuid.uuid4().hex}.pdf")
    os.makedirs(settings.upload_dir, exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(content)

    text, page_count = extract_text(content)
    document = Document(
        organisation_id=conversation.organisation_id,
        conversation_id=conversation.id,
        filename=os.path.basename(filename),
        file_path=file_path,
        extracted_text=text or None,
        page_count=page_count,
    )
    session.add(document)
    await session.commit()
    await session.refresh(document)
    await record_notes(session, document)
    logger.info("document_added", document_id=document.id, pages=page_count)
    return document


async def get_document(
    session: AsyncSession, organisation_id: str, document_id: str
) -> Document | None:
    stmt = select(Document).where(
        Document.id == document_id, Document.organisation_id == organisation_id
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def document_for_conversation(session: AsyncSession, conversation_id: str) -> Document | None:
    stmt = (
        select(Document)
        .where(Document.conversation_id == conversation_id)
        .order_by(Document.uploaded_at.desc())
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def search_documents(
    session: AsyncSession, organisation_id: str, query: str, limit: int = 5
) -> list[dict[str, str]]:
    stmt = (
        select(Document)
        .where(
            Document.organisation_id == organisation_id,
            Document.extracted_text.ilike(f"%{query}%"),
        )
        .limit(limit)
    )
    results: list[dict[str, str]] = []
    for document in (await session.execute(stmt)).scalars().all():
        text = document.extracted_text or ""
        at = text.lower().find(query.lower())
        results.append(
            {"filename": document.filename, "snippet": text[max(at - 200, 0) : at + 400]}
        )
    return results
