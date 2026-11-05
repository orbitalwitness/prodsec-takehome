from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services.auth import user_for_token


def bearer_token(authorization: str) -> str | None:
    """Return the token from an Authorization header, if it has one."""
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token


async def current_user(
    authorization: str = Header(default=""),
    session: AsyncSession = Depends(get_session),
) -> User:
    token = bearer_token(authorization)
    if token is None:
        raise HTTPException(status_code=401, detail="Sign in to continue")
    user = await user_for_token(session, token)
    if user is None:
        raise HTTPException(status_code=401, detail="Your session has expired")
    return user
