# Architecture

Quill Lane is a FastAPI service with an AI agent. Lawyers upload PDFs to a conversation and ask questions. The agent answers from the document and can use tools.

```
Lawyer ──> API ──> Agent ──> Local model
Email ──────┘        │
                     ├── search_documents   the firm's documents
                     ├── web_fetch          public web pages
                     ├── run_python         sandbox container
                     └── save_report        Markdown report, exported to Word with pandoc
```

## Firms

Each user belongs to one organisation. Conversations, documents, firm notes and reports all carry an `organisation_id`. Customers are competing law firms, so one firm must never see another's data.

## Firm notes

The agent keeps standing notes for each firm. Lines starting "Note to file:" in an uploaded document become firm notes, which saves lawyers from repeating house rules. The agent reads them on every turn.

## Email

Lawyers can email the assistant. The mail provider posts each inbound email to `/api/email/inbound`, signed with a shared secret. Its event carries the SPF, DKIM and DMARC results. The agent's answer goes back to the sender, from a `reply+<thread>@` address so that replies continue the thread.

## Delivery

Engineers ship about 20 changes a day, most of them written by agents. A merge to `main` that passes tests goes to production.
