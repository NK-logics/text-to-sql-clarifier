"""Introspects the target database's schema and formats it for the LLM prompt.

Cached with a TTL instead of re-querying `information_schema` on every
request — schema changes are rare, and this removes a DB round-trip from the
hot path of every single question, which matters for latency.
"""

import logging
import time

from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import get_settings
from app.db.session import get_engine

logger = logging.getLogger(__name__)

_cached_schema_description: str | None = None
_cached_at: float = 0.0


def _describe_schema_sync(engine_sync_conn, allowed_tables: set[str]) -> str:
    inspector = inspect(engine_sync_conn)
    lines: list[str] = []
    for table_name in inspector.get_table_names():
        if table_name not in allowed_tables:
            continue
        columns = inspector.get_columns(table_name)
        col_descriptions = ", ".join(f"{c['name']} ({c['type']})" for c in columns)
        lines.append(f"{table_name}({col_descriptions})")
    return "\n".join(lines)


async def get_schema_description(force_refresh: bool = False) -> str:
    """Returns a compact text description of the allow-listed tables, e.g.:

        customers(id (INTEGER), name (VARCHAR), city (VARCHAR))
        orders(id (INTEGER), customer_id (INTEGER), amount (NUMERIC), ...)

    Used as grounding context in both the clarification and SQL-generation
    prompts so the LLM never has to guess table/column names.
    """
    global _cached_schema_description, _cached_at
    settings = get_settings()

    is_stale = (time.monotonic() - _cached_at) > settings.SCHEMA_CACHE_TTL_SECONDS
    if _cached_schema_description is not None and not is_stale and not force_refresh:
        return _cached_schema_description

    engine: AsyncEngine = get_engine()
    allowed = set(settings.ALLOWED_TABLES)

    async with engine.connect() as conn:
        description = await conn.run_sync(_describe_schema_sync, allowed)

    if not description:
        logger.warning(
            "Schema introspection returned no allow-listed tables. "
            "Check ALLOWED_TABLES matches the actual database schema."
        )

    _cached_schema_description = description
    _cached_at = time.monotonic()
    return description
