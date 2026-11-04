from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import FileResponse

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services.conversation import get_conversation
from quilllane.services.document import add_document, get_document
from quilllane.web.deps import current_user

router = APIRouter(tags=["documents"])


class DocumentOut(BaseModel):
    id: str
    filename: str
    page_count: int

    model_config = {"from_attributes": True}


@router.post(
    "/api/conversations/{conversation_id}/documents",
    response_model=DocumentOut,
    status_code=201,
)
async def upload_endpoint(
    conversation_id: str,
    file: UploadFile,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    found = await get_conversation(session, user.organisation_id, conversation_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    try:
        return await add_document(session, found, file.filename or "document.pdf", await file.read())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/api/documents/{document_id}/content")
async def content_endpoint(
    document_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> FileResponse:
    document = await get_document(session, user.organisation_id, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(document.file_path, filename=document.filename, media_type="application/pdf")
