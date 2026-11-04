from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services import reports
from quilllane.web.deps import current_user

router = APIRouter(prefix="/api/reports", tags=["reports"])

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class ReportOut(BaseModel):
    id: int
    title: str
    markdown: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportWrite(BaseModel):
    title: str
    markdown: str


@router.get("", response_model=list[ReportOut])
async def list_endpoint(
    user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
):
    return await reports.list_reports(session, user.organisation_id)


@router.post("", response_model=ReportOut, status_code=201)
async def create_endpoint(
    body: ReportWrite,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    return await reports.create_report(
        session, user.organisation_id, None, body.title, body.markdown
    )


@router.get("/{report_id}", response_model=ReportOut)
async def get_endpoint(
    report_id: int,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    found = await reports.get_report(session, user.organisation_id, report_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return found


@router.put("/{report_id}", response_model=ReportOut)
async def update_endpoint(
    report_id: int,
    body: ReportWrite,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    found = await reports.get_report(session, user.organisation_id, report_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Report not found")
    found.title = body.title
    found.markdown = body.markdown
    await session.commit()
    return found


@router.get("/{report_id}/export")
async def export_endpoint(
    report_id: int,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Response:
    found = await reports.get_report_for_export(session, report_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return Response(
        content=await reports.export_docx(found),
        media_type=DOCX,
        headers={"Content-Disposition": f'attachment; filename="report-{report_id}.docx"'},
    )
