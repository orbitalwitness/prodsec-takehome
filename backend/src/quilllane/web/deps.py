from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services.auth import user_for_token


async def current_user(
    authorization: str = Header(default=""),
    session: AsyncSession = Depends(get_session),
) -> User:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Sign in to continue")
    user = await user_for_token(session, token)
    if user is None:
        raise HTTPException(status_code=401, detail="Your session has expired")
    return user
