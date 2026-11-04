"""Creates two law firms with a little work in each, once, on first start."""

from __future__ import annotations

from pathlib import Path

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import Conversation, FirmNote, Message, Organisation, Report, User
from quilllane.services.auth import hash_password
from quilllane.services.document import add_document
from quilllane.services.email import FIRST_THREAD_NUMBER

logger = structlog.get_logger()

SAMPLES = Path("sample-docs")


async def seed(session: AsyncSession) -> None:
    if (await session.execute(select(func.count(Organisation.id)))).scalar():
        return

    alder = Organisation(name="Alder & Finch LLP")
    marlowe = Organisation(name="Marlowe Street Legal")
    session.add_all([alder, marlowe])
    await session.flush()

    amira = User(
        organisation_id=alder.id,
        email="amira@alderfinch.example",
        name="Amira Shah",
        password_hash=hash_password("alder-demo-1"),
    )
    ben = User(
        organisation_id=alder.id,
        email="ben@alderfinch.example",
        name="Ben Carter",
        password_hash=hash_password("alder-demo-2"),
    )
    carla = User(
        organisation_id=marlowe.id,
        email="carla@marlowestreet.example",
        name="Carla Mendes",
        password_hash=hash_password("marlowe-demo-1"),
    )
    session.add_all([amira, ben, carla])
    await session.flush()

    lease = Conversation(
        organisation_id=alder.id, created_by_id=amira.id, title="100 Bishopsgate lease review"
    )
    email_thread = Conversation(
        organisation_id=alder.id,
        created_by_id=ben.id,
        title="Lot 7 title queries",
        thread_number=FIRST_THREAD_NUMBER,
    )
    environmental = Conversation(
        organisation_id=marlowe.id, created_by_id=carla.id, title="Manchester site acquisition"
    )
    session.add_all([lease, email_thread, environmental])
    await session.flush()

    session.add_all(
        [
            Message(
                conversation_id=email_thread.id,
                role="user",
                content="Our client's offer on Lot 7 is 4.2 million. Please check the title.",
            ),
            Message(
                conversation_id=email_thread.id,
                role="assistant",
                content="The title report shows one restrictive covenant to review before exchange.",
            ),
            FirmNote(organisation_id=alder.id, text="Use UK spelling in client-facing reports."),
            Report(
                organisation_id=alder.id,
                conversation_id=lease.id,
                title="100 Bishopsgate lease summary",
                markdown="# Lease summary\n\nTerm: 15 years. Break at year 10. Rent: 1.1 million.",
            ),
            Report(
                organisation_id=marlowe.id,
                conversation_id=environmental.id,
                title="Manchester site: confidential risk note",
                markdown=(
                    "# Confidential risk note\n\n"
                    "Client intends to bid 12.5 million for the Manchester site. "
                    "Contamination remediation is estimated at 900,000."
                ),
            ),
        ]
    )
    await session.commit()

    for conversation, filename in [
        (lease, "commercial-lease-100-bishopsgate.pdf"),
        (email_thread, "title-report-lot-7.pdf"),
        (environmental, "environmental-assessment-manchester.pdf"),
    ]:
        await add_document(session, conversation, filename, (SAMPLES / filename).read_bytes())

    logger.info("seeded")
