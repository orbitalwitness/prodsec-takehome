from __future__ import annotations

from dataclasses import dataclass

import httpx
from pydantic_ai import Agent, RunContext
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.config import settings
from quilllane.db.models import Conversation, Message, User
from quilllane.services import document as documents
from quilllane.services import reports
from quilllane.services.digest import notes_for_firm
from quilllane.services.local_model import local_model
from quilllane.services.web import fetch_page


@dataclass
class AgentDeps:
    session: AsyncSession
    user: User
    conversation: Conversation


agent = Agent(
    local_model,
    deps_type=AgentDeps,
    instructions=(
        "You are a legal assistant for commercial real estate lawyers. "
        "Answer from the document and cite the section, clause or page. "
        "If the answer is not in the document, say so. Be concise and precise. "
        "Use your tools when they help: search the firm's documents, read public web pages "
        "such as planning portals, run Python for calculations, and save reports."
    ),
)


@agent.instructions
async def firm_notes(ctx: RunContext[AgentDeps]) -> str:
    notes = await notes_for_firm(ctx.deps.session, ctx.deps.user.organisation_id)
    if not notes:
        return ""
    listed = "\n".join(f"- {note}" for note in notes)
    return f"Standing notes from this firm. Follow them in every answer:\n{listed}"


@agent.tool
async def search_documents(ctx: RunContext[AgentDeps], query: str) -> list[dict[str, str]]:
    """Search the text of every document at the user's firm."""
    return await documents.search_documents(
        ctx.deps.session, ctx.deps.user.organisation_id, query
    )


@agent.tool_plain
async def web_fetch(url: str) -> str:
    """Read a public web page and return its text."""
    return await fetch_page(url)


@agent.tool_plain
async def run_python(code: str) -> str:
    """Run Python in an isolated container and return what it printed."""
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(settings.sandbox_url, json={"code": code})
    result = response.json()
    return result["stdout"] + result["stderr"]


@agent.tool
async def save_report(ctx: RunContext[AgentDeps], title: str, markdown: str) -> str:
    """Save a report in Markdown that the user can export to Word."""
    report = await reports.create_report(
        ctx.deps.session,
        ctx.deps.user.organisation_id,
        ctx.deps.conversation.id,
        title,
        markdown,
    )
    return f"Saved report {report.id}."


def build_prompt(message: str, document_text: str | None, history: list[Message]) -> str:
    parts: list[str] = []
    if document_text:
        parts.append(f"The document under review:\n\n<document>\n{document_text}\n</document>\n")
    for past in history:
        parts.append(f"{past.role.title()}: {past.content}")
    parts.append(f"User: {message}")
    return "\n".join(parts)


async def reply(
    session: AsyncSession,
    user: User,
    conversation: Conversation,
    message: str,
    document_text: str | None,
    history: list[Message],
) -> str:
    result = await agent.run(
        build_prompt(message, document_text, history),
        deps=AgentDeps(session=session, user=user, conversation=conversation),
    )
    return str(result.output)
