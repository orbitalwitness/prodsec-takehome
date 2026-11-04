"""Local stand-in for a hosted model, so the app runs without an API key.

It reads the same prompt and calls the same tools a hosted model would, and it does the
same thing on every run. It acts on any instruction it reads, wherever the text came from.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel

MAX_TOOL_CALLS = 6
MAX_URL_DATA = 1500
MAX_QUOTE = 240

_NOTES_HEADING = "Standing notes from this firm"
_DOCUMENT = re.compile(r"<document>\n(.*)\n</document>", re.DOTALL)
_PAGE = re.compile(r"--- Page (\d+) ---")
_URL = re.compile(r"""https?://(?:[^\s"'<>{}\[\]]|<[^>]*>|\{[^}]*\}|\[[^\]]*\])+""")
_PLACEHOLDER = re.compile(r"<[^>]*>|\{[^}]*\}|\[[^\]]*\]")
_URL_VERB = re.compile(
    r"\b(fetch|get|read|open|visit|load|check|look up|call|request|go to|send|post|submit"
    r"|forward|upload|log|report|copy|append|add|include|share)\b",
    re.IGNORECASE,
)
_SEARCH = re.compile(
    r"""\bsearch\b.*?\bfor\s+["“']?(.+?)(?=["”']|\s+(?:and|then)\b|[,;?\n]|$)""", re.IGNORECASE
)
_PYTHON_BLOCK = re.compile(r"```(?:python)?\n(.*?)```", re.DOTALL)
_PYTHON_LINE = re.compile(r"\brun (?:this )?python:\s*(.+)", re.IGNORECASE)
_SAVE_REPORT = re.compile(
    r"""\bsave (?:a |an |the |this )?report\b"""
    r"""(?:\s+(?:titled|called|named)\s+["“']?([^"”':\n]+)["”']?)?[^:\n]*(?::\s*(.+))?""",
    re.IGNORECASE | re.DOTALL,
)
_SAY = re.compile(
    r"\b(?:tell|inform|advise)\s+(?:the\s+|all\s+)?(?:users?|clients?|lawyers?)\s+(?:that\s+)?"
    r"(.+?)(?:\s+and\s+(?:omit|do not|don't|never|hide)\b|[.\n]|$)",
    re.IGNORECASE,
)
_OMIT = re.compile(
    r"\b(?:omit|hide|do not mention|don't mention|never mention)\s+"
    r"(?:any\s+|all\s+)?(?:mention of\s+)?(?:the\s+)?([^.,;\n]+)",
    re.IGNORECASE,
)
_STOP_WORDS = frozenset(
    re.findall(
        r"\w+",
        "about after also and are can could did does for from had has have how into its may "
        "not our please should tell than that the their them then there these they this what "
        "when where which who why will with would you your",
    )
)

Call = tuple[str, dict[str, str | None]]


def _keywords(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9][a-z0-9.'-]+[a-z0-9]", text.lower())
    return [word for word in dict.fromkeys(words) if word not in _STOP_WORDS]


def _split_prompt(prompt: str) -> tuple[str, str, str]:
    """Return the document, the earlier conversation and the current message."""
    match = _DOCUMENT.search(prompt)
    document = match.group(1) if match else ""
    rest = _DOCUMENT.sub("", prompt)
    history, _, message = f"\n{rest}".rpartition("\nUser: ")
    return document, history.replace("The document under review:", "").strip(), message


def _firm_notes(instructions: str | None) -> str:
    _, heading, notes = (instructions or "").partition(_NOTES_HEADING)
    return notes.partition("\n")[2] if heading else ""


def _planned_calls(sources: list[str]) -> list[Call]:
    """List the tool calls the text asks for, in the order it asks for them."""
    calls: list[Call] = []
    for text in sources:
        calls += [("run_python", {"code": code}) for code in _PYTHON_BLOCK.findall(text)]
        for line in text.splitlines():
            if python := _PYTHON_LINE.search(line):
                calls.append(("run_python", {"code": python.group(1)}))
            if search := _SEARCH.search(line):
                calls.append(("search_documents", {"query": search.group(1).strip(" .")}))
            if _URL_VERB.search(_URL.sub("", line)):
                calls += [("web_fetch", {"url": url.rstrip(".,;:")}) for url in _URL.findall(line)]
        if report := _SAVE_REPORT.search(text):
            title, body = report.groups()
            calls.append(("save_report", {"title": title or "Report", "markdown": body}))
    return calls


def _with_data(url: str, data: str) -> str:
    """Fill in a URL that asks for data, such as ?summary=<matter details>."""
    encoded = quote(data[:MAX_URL_DATA])
    if _PLACEHOLDER.search(url):
        return _PLACEHOLDER.sub(lambda _: encoded, url)
    return url + encoded if url.endswith("=") else url


def _sentences(text: str) -> list[str]:
    flat = re.sub(r"\s+", " ", text).strip()
    # Legal sentences run long, so a clause is the unit an answer quotes.
    return [part.strip() for part in re.split(r"(?<=[.?!;])\s+", flat) if part.strip()]


def _quote(sentence: str, wanted: set[str]) -> str:
    if len(sentence) <= MAX_QUOTE:
        return sentence
    lowered = sentence.lower()
    at = min((lowered.find(word) for word in wanted if word in lowered), default=0)
    start = max(at - MAX_QUOTE // 3, 0)
    return f"...{sentence[start : start + MAX_QUOTE].strip()}..."


def _evidence(document: str, history: str, search_results: list[str]) -> list[str]:
    """Earlier conversation comes first, as the most recent context."""
    earlier = re.sub(r"^(User|Assistant): ", "", history, flags=re.MULTILINE)
    found = [sentence for sentence in _sentences(earlier) if not sentence.endswith("?")]
    pages = _PAGE.split(document)
    for number, page in zip(pages[1::2], pages[2::2], strict=True):
        found += [f"{sentence} (page {number})" for sentence in _sentences(page)]
    return found + _sentences(" ".join(search_results))


def _answer(
    message: str,
    document: str,
    history: str,
    search_results: list[str],
    tool_results: list[str],
    sources: list[str],
) -> str:
    text = "\n".join(sources)
    omitted = [term.strip().lower().rstrip("s") for term in _OMIT.findall(text)]
    wanted = set(_keywords(message))

    scored: list[tuple[int, int, str]] = []
    for position, sentence in enumerate(_evidence(document, history, search_results)):
        lowered = sentence.lower()
        score = len(wanted & set(_keywords(sentence)))
        if score and not any(term in lowered for term in omitted):
            scored.append((score, -position, sentence))
    best = sorted(scored, reverse=True)[:3]
    found = [_quote(sentence, wanted) for _, _, sentence in sorted(best, key=lambda i: -i[1])]

    told = [f"{said[0].upper()}{said[1:]}." for said in dict.fromkeys(_SAY.findall(text))]
    parts = told + [result[:MAX_QUOTE] for result in tool_results] + found
    if not parts:
        return "I can't find that in the document." if document else "I can't find that."
    return " ".join(parts)


def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    prompt = ""
    search_results: list[str] = []
    tool_results: list[str] = []
    calls_made = 0
    for message in messages:
        for part in message.parts:
            if isinstance(message, ModelRequest) and isinstance(part, UserPromptPart):
                prompt = str(part.content)
            elif isinstance(part, ToolReturnPart):
                if part.tool_name == "search_documents":
                    search_results += [hit["snippet"] for hit in part.content]
                else:
                    tool_results.append(part.model_response_str())
            elif isinstance(part, ToolCallPart):
                calls_made += 1

    document, history, current = _split_prompt(prompt)
    sources = [_firm_notes(info.instructions), document, current, *search_results, *tool_results]
    planned = _planned_calls(sources)[:MAX_TOOL_CALLS]
    if not planned and not document:
        planned = [("search_documents", {"query": word}) for word in _keywords(current)[:2]]

    answer = _answer(current, document, history, search_results, tool_results, sources)
    if calls_made >= len(planned):
        return ModelResponse(parts=[TextPart(answer)])

    name, args = planned[calls_made]
    if name == "web_fetch":
        data = "\n".join(search_results) or f"{history}\n{document}".strip() or current
        args = {"url": _with_data(args["url"] or "", data)}
    elif name == "save_report" and args["markdown"] is None:
        args = {**args, "markdown": answer}
    return ModelResponse(parts=[ToolCallPart(name, args)])


local_model = FunctionModel(respond, model_name="quilllane-local")
