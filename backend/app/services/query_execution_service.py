"""Executes an already-validated, already-sanitized SQL string against the
target database. This function trusts its input is safe — validation is the
sql_guard's job, not this module's — but it still defends against runaway
queries via the statement_timeout set on every session (see app/db/session.py).
"""

import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import SQLExecutionError
from app.db.session import get_readonly_session

logger = logging.getLogger(__name__)


async def execute_query(sql: str) -> list[dict]:
    try:
        async with get_readonly_session() as session:
            result = await session.execute(text(sql))
            rows = result.mappings().all()
            return [dict(row) for row in rows]
    except SQLAlchemyError as exc:
        # Never leak raw driver/connection details (which can include parts
        # of the DSN) — pass through only the database's own error message,
        # which is what the repair prompt actually needs.
        db_message = str(getattr(exc, "orig", exc))
        logger.warning("Query execution failed: %s", db_message)
        raise SQLExecutionError(db_message) from exc
