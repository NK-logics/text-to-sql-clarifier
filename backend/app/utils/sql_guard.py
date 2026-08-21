"""SQL safety guard: the last line of defense before a generated query ever
touches the database, on top of (not instead of) a SELECT-only DB role.

Deliberately built on `sqlglot`'s AST, not regex/string matching. Regex-based
"does the string contain DELETE" checks are trivially defeated (comments,
CTEs, case tricks); parsing to an actual syntax tree and inspecting node
types is not.

Checks performed, in order:
  1. Parses cleanly as SQL at all.
  2. Exactly one statement (blocks `SELECT 1; DROP TABLE x;`-style stacking).
  3. No write/DDL nodes ANYWHERE in the parse tree — not just at the top
     level. This matters because Postgres supports data-modifying CTEs, e.g.
     `WITH deleted AS (DELETE FROM customers RETURNING *) SELECT * FROM deleted`
     parses with a `SELECT` at the root but contains a real `DELETE`. A
     root-type-only check would miss this entirely.
  4. Every referenced table is on the configured allow-list (also blocks
     `information_schema`/`pg_catalog` probing, since those aren't allow-listed).
  5. A LIMIT is enforced — injected if missing, clamped down if it exceeds
     the configured maximum. Protects both latency and the LLM's context
     window on the next turn (nobody needs 500k rows echoed back to summarize).
"""
from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


_DISALLOWED_NODE_TYPES: tuple[type[exp.Expression], ...] = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.TruncateTable,
    exp.Grant,
    exp.Merge,
    exp.Command,
)


@dataclass
class SQLGuardResult:
    is_valid: bool
    sanitized_sql: str | None = None
    error: str | None = None
    referenced_tables: list[str] | None = None


def validate_and_sanitize(
    sql: str,
    allowed_tables: set[str],
    max_row_limit: int,
    dialect: str = "postgres",
) -> SQLGuardResult:

    sql = sql.strip().rstrip(";")

    # ---------------------------------------------------------
    # 1. Parse SQL
    # ---------------------------------------------------------

    try:
        statements = sqlglot.parse(sql, read=dialect)

    except ParseError as exc:
        return SQLGuardResult(
            is_valid=False,
            error=f"SQL failed to parse: {exc}",
        )

    statements = [
        statement
        for statement in statements
        if statement is not None
    ]

    # ---------------------------------------------------------
    # 2. Prevent empty queries / statement stacking
    # ---------------------------------------------------------

    if len(statements) == 0:
        return SQLGuardResult(
            is_valid=False,
            error="No valid SQL statement was provided.",
        )

    if len(statements) > 1:
        return SQLGuardResult(
            is_valid=False,
            error=(
                f"Multiple SQL statements detected ({len(statements)}). "
                "Only one read-only SELECT statement is allowed."
            ),
        )

    parsed = statements[0]

    # ---------------------------------------------------------
    # 3. Detect destructive/write operations
    # ---------------------------------------------------------

    for disallowed_type in _DISALLOWED_NODE_TYPES:
        if parsed.find(disallowed_type):

            operation = disallowed_type.__name__.upper()

            return SQLGuardResult(
                is_valid=False,
                error=(
                    f"Forbidden SQL operation detected: {operation}. "
                    "Only read-only SELECT queries are allowed."
                ),
            )

    # ---------------------------------------------------------
    # 4. Only SELECT / UNION allowed
    # ---------------------------------------------------------

    if parsed.key not in ("select", "union"):
        return SQLGuardResult(
            is_valid=False,
            error="Only SELECT queries are allowed.",
        )

    # ---------------------------------------------------------
    # 5. Extract referenced tables
    # ---------------------------------------------------------

    referenced_tables = {
        table.name.lower()
        for table in parsed.find_all(exp.Table)
    }

    # CTE names aren't real database tables.
    cte_names = {
        cte.alias.lower()
        for cte in parsed.find_all(exp.CTE)
        if cte.alias
    }

    real_table_refs = referenced_tables - cte_names

    # ---------------------------------------------------------
    # 6. Table allow-list
    # ---------------------------------------------------------

    allowed_lower = {
        table.lower()
        for table in allowed_tables
    }

    disallowed_refs = real_table_refs - allowed_lower

    if disallowed_refs:
        return SQLGuardResult(
            is_valid=False,
            error=(
                "Query references table(s) not in the allow-list: "
                f"{', '.join(sorted(disallowed_refs))}"
            ),
        )

    # ---------------------------------------------------------
    # 7. Enforce maximum result size
    # ---------------------------------------------------------

    final_limit = max_row_limit

    existing_limit = parsed.args.get("limit")

    if existing_limit is not None:
        try:
            requested = int(existing_limit.expression.this)
            final_limit = min(
                requested,
                max_row_limit,
            )

        except (TypeError, ValueError, AttributeError):
            final_limit = max_row_limit

    sanitized = parsed.limit(final_limit)

    # ---------------------------------------------------------
    # 8. Return safe query
    # ---------------------------------------------------------

    return SQLGuardResult(
        is_valid=True,
        sanitized_sql=sanitized.sql(dialect=dialect),
        referenced_tables=sorted(real_table_refs),
    )