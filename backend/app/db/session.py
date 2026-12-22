from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.core.errors import DomainError


class Database:
    """Owns the connection pool. Nothing connects until the first query."""

    def __init__(self, settings: Settings) -> None:
        self._engine = None
        if url := settings.sqlalchemy_url:
            # prepare_threshold=None: Neon's pooler does not keep prepared statements.
            engine = create_async_engine(
                url, pool_pre_ping=True, connect_args={"prepare_threshold": None}
            )
            if settings.db_schema:
                engine = engine.execution_options(schema_translate_map={None: settings.db_schema})
            self._engine = engine
            self._sessions = async_sessionmaker(engine, expire_on_commit=False)

    @property
    def configured(self) -> bool:
        return self._engine is not None

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        if self._engine is None:
            raise DomainError("DATABASE_UNAVAILABLE", "No database is configured.", 503)
        async with self._sessions() as session:
            yield session

    async def dispose(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()
