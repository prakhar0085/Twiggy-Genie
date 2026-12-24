"""Who is calling a tool, and how failures reach the assistant."""

import contextlib
import uuid
from collections.abc import AsyncIterator

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError
from app.db.models import User
from app.db.session import Database


@contextlib.asynccontextmanager
async def caller(database: Database) -> AsyncIterator[tuple[AsyncSession, User]]:
    """A database session and the user who owns the bearer token.

    The user comes only from the token, never from a tool argument. A business-rule
    refusal becomes a tool error reading "CODE: message".
    """
    token = get_access_token()
    try:
        async with database.session() as db:
            user = await db.get(User, uuid.UUID(token.subject)) if token else None
            if user is None:
                raise DomainError("UNAUTHENTICATED", "Unknown user.", 401)
            yield db, user
    except DomainError as error:
        raise ToolError(f"{error.code}: {error.message}") from error
