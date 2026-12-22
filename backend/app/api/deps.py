from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import User
from app.domain.auth import service

SESSION_COOKIE = "twiggy_session"


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.database.session() as session:
        yield session


Db = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(request: Request, db: Db) -> User:
    """The caller, from a bearer token or else the session cookie."""
    scheme, _, bearer = request.headers.get("authorization", "").partition(" ")
    user = None
    if scheme.lower() == "bearer" and bearer:
        user = await service.user_for_token(db, bearer, ("session", "mcp", "eval"))
    elif cookie := request.cookies.get(SESSION_COOKIE):
        user = await service.user_for_token(db, cookie, ("session",))
    if user is None:
        raise DomainError("UNAUTHENTICATED", "Log in to continue.", 401)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_session_user(request: Request, db: Db) -> User:
    """Only a logged-in browser. A leaked bearer token cannot mint more tokens."""
    cookie = request.cookies.get(SESSION_COOKIE)
    user = await service.user_for_token(db, cookie, ("session",)) if cookie else None
    if user is None:
        raise DomainError("UNAUTHENTICATED", "Log in to continue.", 401)
    return user


SessionUser = Annotated[User, Depends(get_session_user)]
