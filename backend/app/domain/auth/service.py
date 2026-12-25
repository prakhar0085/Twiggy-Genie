"""Accounts, tokens and profiles. No FastAPI here."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.core.security import hash_password, hash_token, new_token, verify_password
from app.db.models import Profile, Token, User
from app.domain.cities import CITIES
from app.schemas.profile import ProfileData


def _profile_columns(data: ProfileData) -> dict:
    lat, lng = CITIES[data.city]
    return data.model_dump() | {"lat": lat, "lng": lng}


async def signup(db: AsyncSession, email: str, password: str, profile: ProfileData) -> User:
    user = User(email=email.lower(), password_hash=hash_password(password))
    user.profile = Profile(**_profile_columns(profile))
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise DomainError("EMAIL_TAKEN", "That email is already registered.", 409) from error
    return user


async def create_eval_user(db: AsyncSession, profile: ProfileData) -> User:
    """A fresh account with no login, used by the automated graders."""
    user = User(is_eval=True)
    user.profile = Profile(**_profile_columns(profile))
    db.add(user)
    await db.commit()
    return user


async def authenticate(db: AsyncSession, email: str, password: str) -> User:
    user = await db.scalar(select(User).where(User.email == email.lower()))
    if not verify_password(password, user.password_hash if user else None):
        raise DomainError("INVALID_CREDENTIALS", "Wrong email or password.", 401)
    return user


async def issue_token(db: AsyncSession, user_id: uuid.UUID, kind: str, days: float) -> str:
    token = new_token()
    expires = datetime.now(UTC) + timedelta(days=days)
    db.add(Token(token_hash=hash_token(token), user_id=user_id, kind=kind, expires_at=expires))
    await db.commit()
    return token


async def user_for_token(db: AsyncSession, token: str, kinds: tuple[str, ...]) -> User | None:
    return await db.scalar(
        select(User)
        .join(Token, Token.user_id == User.id)
        .where(
            Token.token_hash == hash_token(token),
            Token.kind.in_(kinds),
            Token.revoked_at.is_(None),
            Token.expires_at > func.now(),
        )
    )


async def revoke_token(db: AsyncSession, token: str) -> None:
    await db.execute(
        update(Token).where(Token.token_hash == hash_token(token)).values(revoked_at=func.now())
    )
    await db.commit()


async def revoke_user_tokens(db: AsyncSession, user_id: uuid.UUID, kind: str) -> None:
    await db.execute(
        update(Token)
        .where(Token.user_id == user_id, Token.kind == kind, Token.revoked_at.is_(None))
        .values(revoked_at=func.now())
    )
    await db.commit()


async def update_profile(db: AsyncSession, user: User, data: ProfileData) -> User:
    for column, value in _profile_columns(data).items():
        setattr(user.profile, column, value)
    await db.commit()
    return user
