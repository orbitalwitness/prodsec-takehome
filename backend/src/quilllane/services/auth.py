from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.config import settings
from quilllane.db.models import AuthSession, User

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

_failures: dict[str, list[float]] = defaultdict(list)


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt_hex, _ = stored.split(":", 1)
    return hmac.compare_digest(hash_password(password, bytes.fromhex(salt_hex)), stored)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def is_locked_out(email: str) -> bool:
    cutoff = time.monotonic() - WINDOW_SECONDS
    _failures[email] = [t for t in _failures[email] if t > cutoff]
    return len(_failures[email]) >= MAX_FAILURES


async def login(session: AsyncSession, email: str, password: str) -> str | None:
    """Return a new session token, or None if the credentials are wrong."""
    user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        _failures[email].append(time.monotonic())
        return None
    _failures.pop(email, None)
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=settings.session_hours)
    session.add(AuthSession(token_hash=hash_token(token), user_id=user.id, expires_at=expires_at))
    await session.commit()
    return token


async def user_for_token(session: AsyncSession, token: str) -> User | None:
    now = datetime.now(UTC).replace(tzinfo=None)
    stmt = (
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(AuthSession.token_hash == hash_token(token), AuthSession.expires_at > now)
    )
    return (await session.execute(stmt)).scalar_one_or_none()
