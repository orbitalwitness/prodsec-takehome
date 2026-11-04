from __future__ import annotations

import asyncio
import re
import subprocess
import tempfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import Report

# Remote images would make the export slow and leak the reader's IP to third parties.
_REMOTE_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*(?:https?:|file:|//)[^)]*\)", re.IGNORECASE)


async def create_report(
    session: AsyncSession,
    organisation_id: str,
    conversation_id: str | None,
    title: str,
    markdown: str,
) -> Report:
    report = Report(
        organisation_id=organisation_id,
        conversation_id=conversation_id,
        title=title,
        markdown=markdown,
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return report


async def list_reports(session: AsyncSession, organisation_id: str) -> list[Report]:
    stmt = (
        select(Report)
        .where(Report.organisation_id == organisation_id)
        .order_by(Report.created_at.desc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def get_report(session: AsyncSession, organisation_id: str, report_id: int) -> Report | None:
    stmt = select(Report).where(Report.id == report_id, Report.organisation_id == organisation_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_report_for_export(session: AsyncSession, report_id: int) -> Report | None:
    """Load a report for the export step, which also runs for scheduled exports."""
    return await session.get(Report, report_id)


def _render_docx(markdown: str) -> bytes:
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "report.md"
        target = Path(folder) / "report.docx"
        source.write_text(_REMOTE_IMAGE.sub("", markdown))
        subprocess.run(
            ["pandoc", str(source), "--from", "markdown", "--to", "docx", "-o", str(target)],
            check=True,
            capture_output=True,
            timeout=30,
        )
        return target.read_bytes()


async def export_docx(report: Report) -> bytes:
    return await asyncio.to_thread(_render_docx, report.markdown)
