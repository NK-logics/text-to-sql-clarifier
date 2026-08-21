"""Async engine/session setup for the TARGET database — the one being queried
in natural language. This is intentionally separate from any app-internal
database; this project has none (conversation state is in-memory).

The connecting role must be a Postgres user with SELECT-only grants (see
backend/db/schema.sql). That's enforced outside this code, at the database
level — the SQL guard in app/utils/sql_guard.py is defense in depth on top
of it, not a substitute for it.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.DATABASE_URL,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_POOL_MAX_OVERFLOW,
            pool_pre_ping=True,
            # Statement timeout is enforced per-connection below, not here —
            # asyncpg needs it set via a session-level SET command.
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _session_factory


@asynccontextmanager
async def get_readonly_session() -> AsyncIterator[AsyncSession]:
    """Yields a session with a hard statement timeout set, so a runaway or
    accidentally-unbounded query can never hang a worker indefinitely."""
    settings = get_settings()
    session_factory = get_session_factory()
    async with session_factory() as session:
        await session.execute(text(f"SET statement_timeout = {settings.DB_STATEMENT_TIMEOUT_MS}"))
        yield session


async def dispose_engine() -> None:
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
