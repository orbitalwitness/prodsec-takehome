from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from quilllane.db.models import User
from quilllane.db.session import get_session
from quilllane.services.auth import is_locked_out, login
from quilllane.web.deps import current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    token: str


class UserOut(BaseModel):
    id: str
    organisation_id: str
    email: str
    name: str

    model_config = {"from_attributes": True}


@router.post("/login", response_model=LoginResponse)
async def login_endpoint(
    body: LoginRequest, session: AsyncSession = Depends(get_session)
) -> LoginResponse:
    if is_locked_out(body.email):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in 15 minutes.")
    token = await login(session, body.email, body.password)
    if token is None:
        raise HTTPException(status_code=401, detail="Wrong email or password")
    return LoginResponse(token=token)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(current_user)) -> User:
    return user
