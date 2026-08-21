"""Summarizes query results into a natural-language answer.

Uses the cheap/fast triage model, not the SQL model — summarizing a handful
of already-correct rows is an easy task and doesn't need the larger model's
reasoning budget. Only a capped sample of rows is ever sent to the LLM, both
to bound token cost and because the model doesn't need the full result set
to describe it accurately.
"""

import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.services.llm_service import get_triage_llm

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "Answer the user's question in one or two plain-English sentences, "
    "using ONLY the information explicitly present in the query result data. "
    "Be specific with names, counts, dates, and numeric values where relevant. "
    "Do not invent or infer information that is not present in the result. "
    "The application handles empty result sets before calling you. "
    "Therefore, if you receive query result rows, NEVER say that no matching records "
    "were found and NEVER claim that the result set is empty. "
    "In particular, never add a currency symbol or currency name such as $, ₹, €, GBP, USD, or INR "
    "unless that currency is explicitly present in the query result. "
    "Do not invent units, percentages, labels, locations, categories, or dates. "
    "Preserve numeric values faithfully; you may add thousands separators for readability "
    "but must not change their meaning. "
    "Do not mention SQL, JSON, database internals, or implementation details unless the user asks."
)

_MAX_ROWS_IN_PROMPT = 20

def summarize_result(
    question: str,
    rows: list[dict],
    truncated: bool = False,
) -> str:

    # Deterministic empty-result handling.
    # Never ask the LLM to decide whether rows are empty.
    if not rows:
        return "No matching records were found."

    llm = get_triage_llm()

    sample = rows[:_MAX_ROWS_IN_PROMPT]
    payload = json.dumps(sample, default=str)

    result_note = (
        "The query returned more rows than are included below. "
        "The JSON contains only a sample, so do not imply that the listed rows are exhaustive."
        if truncated
        else "The JSON below contains the complete query result."
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Question: {question}\n\n"
                f"{result_note}\n\n"
                f"Query result (JSON): {payload}"
            )
        ),
    ]

    try:
        response = llm.invoke(messages)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Result summarization call failed")
        return "Here are the results for your question (summary generation failed)."

    return response.content.strip()