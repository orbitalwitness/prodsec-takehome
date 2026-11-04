from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quilllane.db.models import Base
from quilllane.db.session import async_session, engine
from quilllane.seed import seed
from quilllane.web.routers import auth, conversations, documents, email, messages, reports


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with async_session() as session:
        await seed(session)
    yield


app = FastAPI(title="Quill Lane", version="0.4.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, conversations, messages, documents, reports, email):
    app.include_router(module.router)
