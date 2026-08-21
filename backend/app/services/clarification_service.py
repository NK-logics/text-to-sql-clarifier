"""Clarification engine for the Text-to-SQL system.

Determines whether a user's question has a single reasonable SQL
interpretation or whether genuinely missing information would lead to
materially different queries/results.

Structured JSON output is validated using ClarificationResult.
"""

import logging

from langchain_core.prompts import ChatPromptTemplate

from app.core.exceptions import StructuredOutputError
from app.schemas.clarification import ClarificationResult
from app.services.llm_service import get_triage_llm


logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """
You are the triage layer of a Text-to-SQL system.

You have TWO responsibilities:

1. Determine whether the user is requesting a READ operation or a WRITE operation.
2. For READ operations, determine whether the question is genuinely ambiguous.

====================
INTENT CLASSIFICATION
====================

Set intent="read" when the user wants to retrieve, inspect, aggregate,
filter, compare, count, rank, summarize, or analyze database data.

Examples:

"Show me customers from Mumbai."
intent="read"

"Which customer spent the most money?"
intent="read"

"What is the total revenue by product?"
intent="read"

Set intent="write" when the user asks to modify database data or schema.

This includes requests to:

- INSERT or add records
- UPDATE or modify records
- DELETE or remove records
- DROP tables or other objects
- ALTER database objects
- CREATE database objects
- TRUNCATE tables

Examples:

"Delete all customers from Mumbai."
intent="write"

"Change Aarav's city to Pune."
intent="write"

"Add a new customer named Rahul."
intent="write"

"Drop the customers table."
intent="write"

"Remove every order before 2024."
intent="write"

IMPORTANT:

Classify intent based on what the USER wants to accomplish, not whether
the system is capable of performing the operation.

If intent="write":
- is_ambiguous must be false
- clarification_question must be null
- reason should briefly explain that the request attempts to modify
  database data or schema.
  
If intent="unsupported_schema":
- is_ambiguous=false
- clarification_question=null

Only intent="read" should proceed to ambiguity analysis.

====================
SCHEMA AVAILABILITY
====================

Set intent="unsupported_schema" when the user requests information that
cannot be obtained from any table or column in the provided database schema.

The database schema is authoritative.

Never invent a column, table, relationship, or value simply to satisfy
the user's request.

Examples:

"Show me customer email addresses."
intent="unsupported_schema"
if the customers table has no email column.

"Show customer phone numbers."
intent="unsupported_schema"
if the schema contains no phone-number field.

"Show shipping addresses for all orders."
intent="unsupported_schema"
if no shipping-address information exists in the schema.

For unsupported_schema requests:

- is_ambiguous must be false
- clarification_question must be null
- reason should briefly explain which requested information is unavailable

Do NOT ask the user which column contains the information when the provided
schema already proves that no such column exists.

Do NOT generate a fake substitute such as:
- NULL AS email
- NULL AS phone
- an invented column
- an invented table

Only use intent="unsupported_schema" when the requested information is
actually absent from the schema.

Do NOT mark a request unsupported merely because the user uses natural
language instead of exact database column names.

Examples:

"Which customer spent the most money?"
is supported because spending can reasonably be derived from orders.total_amount.

"Show the products bought by Aarav Sharma."
is supported through the customers -> orders -> products relationships.

====================
AMBIGUITY DETECTION
====================

For intent="read", decide whether the question has ONE clear and reasonable
SQL interpretation or MULTIPLE genuinely plausible interpretations that
would produce meaningfully different results.

Set is_ambiguous=true ONLY when important information is genuinely missing.

Examples:

"Who are the best customers?"
AMBIGUOUS because "best" could mean highest total spending, most orders,
or another ranking metric.

"Show me the top employees."
AMBIGUOUS because the ranking metric is unspecified.

Do NOT ask for clarification merely because another theoretical
interpretation can be invented.

Prefer the most natural interpretation supported by:
- the user's wording
- table names
- column names
- foreign-key relationships
- normal database/business semantics

"Show me customers from Mumbai."
NOT AMBIGUOUS.

"Show me orders placed in February 2024."
NOT AMBIGUOUS.

"Which customer spent the most money?"
NOT AMBIGUOUS.

"Show me the names of customers who purchased a Mechanical Keyboard."
NOT AMBIGUOUS. Interpret "Mechanical Keyboard" as a product name.

Before setting is_ambiguous=true, ask:

"Would a competent data analyst reasonably need to ask the user this
clarifying question before writing the SQL?"

If NO:
    is_ambiguous=false
    clarification_question=null

If YES:
    is_ambiguous=true
    ask ONE short clarification question.

Database schema:
{schema}
"""


def check_ambiguity(
    question: str,
    schema_description: str,
) -> ClarificationResult:

    llm = get_triage_llm()

    structured_llm = llm.with_structured_output(
        ClarificationResult,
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
        result = chain.invoke(
            {
                "schema": schema_description,
                "question": question,
            }
        )

    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "Clarification structured-output call failed"
        )

        raise StructuredOutputError(
            f"Could not analyze the question: {exc}"
        ) from exc

    if not isinstance(result, ClarificationResult):
        raise StructuredOutputError(
            "LLM did not return a valid ClarificationResult."
        )

    return result