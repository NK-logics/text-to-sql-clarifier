"""LLM client accessors.

Two models are used deliberately, not one:
  - GROQ_TRIAGE_MODEL (small/fast, e.g. llama-3.1-8b-instant): ambiguity
    classification and result summarization. These are comparatively easy
    reasoning tasks done on *every* request, so cost and latency matter most
    here.
  - GROQ_SQL_MODEL (larger, e.g. llama-3.3-70b-versatile): SQL generation
    and repair, where mistakes are expensive (wrong query = wrong answer or
    a wasted DB round-trip) and the reasoning is genuinely harder.

This tiering is a real cost/latency lever, not just an implementation
detail — cutting the average per-request LLM cost significantly since most
questions aren't ambiguous and only pay the cheap-model price for triage.
"""

from functools import lru_cache

from langchain_groq import ChatGroq

from app.core.config import get_settings
from app.core.exceptions import LLMConfigurationError


def _require_api_key() -> str:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise LLMConfigurationError(
            "GROQ_API_KEY is not set. Get a free key at https://console.groq.com/keys."
        )
    return settings.GROQ_API_KEY


@lru_cache(maxsize=1)
def get_triage_llm() -> ChatGroq:
    settings = get_settings()
    return ChatGroq(
        model=settings.GROQ_TRIAGE_MODEL,
        api_key=_require_api_key(),
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
        timeout=settings.LLM_REQUEST_TIMEOUT_SECONDS,
    )


@lru_cache(maxsize=1)
def get_sql_llm() -> ChatGroq:
    settings = get_settings()
    return ChatGroq(
        model=settings.GROQ_SQL_MODEL,
        api_key=_require_api_key(),
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
        timeout=settings.LLM_REQUEST_TIMEOUT_SECONDS,
    )
