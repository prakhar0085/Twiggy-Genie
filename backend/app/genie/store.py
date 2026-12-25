"""Conversations in the database. Each belongs to one user."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import ChatConversation
from app.genie.conversation import Conversation, from_json, to_json


async def _find(db: AsyncSession, user_id: uuid.UUID, conversation_id: str) -> ChatConversation:
    """Another user's conversation is reported like one that does not exist."""
    try:
        wanted = uuid.UUID(conversation_id)
    except ValueError:
        wanted = None
    row = await db.scalar(
        select(ChatConversation).where(
            ChatConversation.id == wanted, ChatConversation.user_id == user_id
        )
    )
    if row is None:
        raise DomainError("NOT_FOUND", "No such conversation.", 404)
    return row


async def load(db: AsyncSession, user_id: uuid.UUID, conversation_id: str) -> Conversation:
    return from_json((await _find(db, user_id, conversation_id)).state)


async def create(db: AsyncSession, user_id: uuid.UUID) -> str:
    row = ChatConversation(user_id=user_id, state=to_json(Conversation()))
    db.add(row)
    await db.commit()
    return str(row.id)


async def save(
    db: AsyncSession, user_id: uuid.UUID, conversation_id: str, conversation: Conversation
) -> None:
    (await _find(db, user_id, conversation_id)).state = to_json(conversation)
    await db.commit()
