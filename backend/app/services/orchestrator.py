"""Orchestrates a single turn of the text-to-SQL conversation.

Kept as one coordinating function (not spread across the route) so the
control flow — clarify, then generate, validate, execute, repair-on-failure,
summarize — is readable in one place. Each step it calls out to is itself a
small, independently testable function.
"""

import logging

from app.core.config import get_settings
from app.core.exceptions import SQLExecutionError, SQLValidationError
from app.db.schema_cache import get_schema_description
from app.models.conversation import Conversation
from app.schemas.query import QueryResponse
from app.services import clarification_service, nl_answer_service, sql_generation_service
from app.services.conversation_service import ConversationStore
from app.services.query_execution_service import execute_query
from app.utils.sql_guard import validate_and_sanitize

logger = logging.getLogger(__name__)


def _resolve_question(
    conversation: Conversation,
    incoming_question: str,
) -> str:

    """Resolve a clarification response into a complete question."""

    if conversation.awaiting_clarification:
        resolved = (
            f"Original question: {conversation.original_question}\n"
            f"(This was ambiguous because: {conversation.clarification_reason})\n"
            f"User's clarification: {incoming_question}"
        )

        conversation.awaiting_clarification = False

        return resolved

    return incoming_question


async def _generate_validated_sql(
    question: str, schema_description: str
) -> tuple[str, str, list[dict]]:
    """Generates SQL, validates it, and does up to MAX_SQL_REPAIR_ATTEMPTS
    repair passes if execution fails. Returns (sanitized_sql, explanation)."""
    settings = get_settings()

    generation = sql_generation_service.generate_sql(question, schema_description)
    guard_result = validate_and_sanitize(
        generation.sql_query, set(settings.ALLOWED_TABLES), settings.MAX_ROW_LIMIT
    )
    if not guard_result.is_valid:
        raise SQLValidationError(guard_result.error or "Generated SQL failed validation.")

    last_error: str | None = None
    for attempt in range(settings.MAX_SQL_REPAIR_ATTEMPTS + 1):
        try:
            rows = await execute_query(guard_result.sanitized_sql)
            return guard_result.sanitized_sql, generation.explanation, rows
        except SQLExecutionError as exc:
            last_error = exc.message
            logger.info("SQL execution failed (attempt %d): %s", attempt + 1, last_error)
            if attempt >= settings.MAX_SQL_REPAIR_ATTEMPTS:
                break
            generation = sql_generation_service.repair_sql(
                question, schema_description, guard_result.sanitized_sql, last_error
            )
            guard_result = validate_and_sanitize(
                generation.sql_query, set(settings.ALLOWED_TABLES), settings.MAX_ROW_LIMIT
            )
            if not guard_result.is_valid:
                raise SQLValidationError(guard_result.error or "Repaired SQL failed validation.")

    raise SQLExecutionError(last_error or "Query execution failed after all repair attempts.")


async def handle_query(
    question: str,
    conversation_id: str | None,
    store: ConversationStore,
) -> QueryResponse:

    settings = get_settings()

    conversation = (
        store.try_get(conversation_id)
        if conversation_id
        else None
    )

    if conversation is None:
        conversation = store.create(
            original_question=question
        )

    # ---------------------------------------------------------
    # 1. Resolve clarification follow-up
    # ---------------------------------------------------------

    resolved_question = _resolve_question(
        conversation,
        question,
    )

    # ---------------------------------------------------------
    # 2. Load schema
    # ---------------------------------------------------------

    schema_description = await get_schema_description()

    # ---------------------------------------------------------
    # 3. Triage: intent + ambiguity
    # ---------------------------------------------------------

    clarification = clarification_service.check_ambiguity(
        resolved_question,
        schema_description,
    )

    # ---------------------------------------------------------
    # 4. Reject write / DDL intent with user-friendly feedback
    # ---------------------------------------------------------

    if clarification.intent == "write":

        conversation.record_turn(
            question=question,
            status="error",
        )

        store.save(conversation)

        return QueryResponse(
            conversation_id=conversation.conversation_id,
            status="error",
            error=(
                "This system is read-only. I can retrieve and analyze data, "
                "but I can't add, update, delete, or modify database records "
                "or schema."
            ),
        )
    
    # Requested information does not exist in the schema
    if clarification.intent == "unsupported_schema":
        conversation.record_turn(
            question=question,
            status="error",
        )

        store.save(conversation)

        return QueryResponse(
            conversation_id=conversation.conversation_id,
            status="error",
            error=(
                clarification.reason
                or (
                    "The requested information is not available in the "
                    "current database schema."
                )
            ),
        )

    # ---------------------------------------------------------
    # 5. Ask for clarification when genuinely ambiguous
    # ---------------------------------------------------------

    if clarification.is_ambiguous:

        conversation.awaiting_clarification = True
        conversation.clarification_reason = clarification.reason

        conversation.record_turn(
            question=question,
            status="clarification_needed",
        )

        store.save(conversation)

        return QueryResponse(
            conversation_id=conversation.conversation_id,
            status="clarification_needed",
            clarification_question=clarification.clarification_question,
        )

    # ---------------------------------------------------------
    # 6. Clear read-only question → generate SQL
    # ---------------------------------------------------------

    conversation.resolved_question = resolved_question

    try:
        sanitized_sql, explanation, rows = (
            await _generate_validated_sql(
                resolved_question,
                schema_description,
            )
        )

    except (SQLValidationError, SQLExecutionError) as exc:

        conversation.record_turn(
            question=question,
            status="error",
        )

        store.save(conversation)

        return QueryResponse(
            conversation_id=conversation.conversation_id,
            status="error",
            error=exc.message,
        )

    # ---------------------------------------------------------
    # 7. Generate natural-language answer
    # ---------------------------------------------------------

    truncated = len(rows) >= settings.MAX_ROW_LIMIT

    answer = nl_answer_service.summarize_result(
        resolved_question,
        rows,
        truncated=truncated,
    )

    conversation.record_turn(
        question=question,
        status="answered",
        sql_query=sanitized_sql,
        answer=answer,
    )

    store.save(conversation)

    # ---------------------------------------------------------
    # 8. Final response
    # ---------------------------------------------------------

    return QueryResponse(
        conversation_id=conversation.conversation_id,
        status="answered",
        sql_query=sanitized_sql,
        sql_explanation=explanation,
        answer=answer,
        rows=rows,
        row_count=len(rows),
        truncated=truncated,
    )