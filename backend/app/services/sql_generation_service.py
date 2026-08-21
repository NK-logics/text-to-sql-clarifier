"""Generates SQL from a natural-language question, grounded in the actual
database schema. Also supports "repair" mode: given a query that failed at
the database with a specific error, ask the model to fix it rather than
generating blind and hoping.
"""

import logging

from langchain_core.prompts import ChatPromptTemplate

from app.core.exceptions import StructuredOutputError
from app.schemas.sql_generation import SQLGenerationResult
from app.services.llm_service import get_sql_llm

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are a PostgreSQL expert. Generate a single read-only SELECT query "
    "that answers the user's question, using ONLY the tables and columns in "
    "the schema below. Never use INSERT, UPDATE, DELETE, DROP, ALTER, "
    "TRUNCATE, or any statement other than SELECT. Never reference a table "
    "or column that isn't in the schema.\n\n"

    "TEXT MATCHING RULES:\n"
    "- For user-provided textual values such as names, cities, categories, "
    "payment methods, product names, and roles, prefer case-insensitive "
    "matching unless case is explicitly meaningful.\n"
    "- In PostgreSQL, use ILIKE for case-insensitive text comparison.\n"
    "- Example: if the user asks for payments made using UPI, prefer "
    "method ILIKE 'UPI' rather than method = 'UPI'.\n"
    "- Do not use fuzzy wildcard matching such as '%value%' unless the user "
    "asks for partial/contains matching or the wording clearly implies it.\n"
    "- For exact semantic matching, use ILIKE 'value' without wildcards.\n\n"

    "Database schema:\n{schema}"
)

_REPAIR_HUMAN_TEMPLATE = (
    "Original question: {question}\n\n"
    "You previously generated this query:\n{failed_sql}\n\n"
    "It failed with this database error:\n{db_error}\n\n"
    "Generate a corrected query that answers the original question."
)


def generate_sql(question: str, schema_description: str) -> SQLGenerationResult:
    llm = get_sql_llm()
    structured_llm = llm.with_structured_output(
        SQLGenerationResult,
        method="json_schema",
        strict=True,
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", _SYSTEM_PROMPT),
            ("human", "{question}"),
        ]
    )
    chain = prompt | structured_llm

    try:
        result = chain.invoke({"schema": schema_description, "question": question})
    except Exception as exc:  # noqa: BLE001
        logger.exception("SQL generation structured-output call failed")
        raise StructuredOutputError(f"Could not generate SQL: {exc}") from exc

    if not isinstance(result, SQLGenerationResult):
        raise StructuredOutputError("LLM did not return a valid SQLGenerationResult.")

    return result


def repair_sql(
    question: str, schema_description: str, failed_sql: str, db_error: str
) -> SQLGenerationResult:
    llm = get_sql_llm()
    structured_llm = llm.with_structured_output(SQLGenerationResult)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", _SYSTEM_PROMPT),
            ("human", _REPAIR_HUMAN_TEMPLATE),
        ]
    )
    chain = prompt | structured_llm

    try:
        result = chain.invoke(
            {
                "schema": schema_description,
                "question": question,
                "failed_sql": failed_sql,
                "db_error": db_error,
            }
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("SQL repair structured-output call failed")
        raise StructuredOutputError(f"Could not repair SQL: {exc}") from exc

    if not isinstance(result, SQLGenerationResult):
        raise StructuredOutputError("LLM did not return a valid SQLGenerationResult during repair.")

    return result
