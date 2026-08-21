"""Centralized application configuration, sourced from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App metadata ---
    APP_NAME: str = "Text-to-SQL Clarifier API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False

    # --- API ---
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["*"]

    # --- Auth ---
    # Simple shared-secret API key. Good enough for a portfolio/demo deployment;
    # swap for OAuth2/JWT if this ever needed real multi-tenant auth.
    API_KEY: str = ""
    API_KEY_HEADER_NAME: str = "X-API-Key"

    # --- Groq LLM ---
    GROQ_API_KEY: str = ""
    # Tiered models: a small/fast model for cheap triage tasks (ambiguity
    # classification, summarizing results), a larger model only where it's
    # actually needed (SQL generation, which requires more reasoning).
    GROQ_TRIAGE_MODEL: str = "llama-3.1-8b-instant"
    GROQ_SQL_MODEL: str = "llama-3.3-70b-versatile"
    LLM_TEMPERATURE: float = 0.0
    LLM_MAX_TOKENS: int = 1024
    LLM_REQUEST_TIMEOUT_SECONDS: int = 30

    # --- Target database (the DB being queried in natural language) ---
    # Must point to a role with SELECT-only privileges. See db/schema.sql
    # and README for how to provision this role.
    DATABASE_URL: str = "postgresql+asyncpg://sql_readonly:changeme@localhost:5432/sales_demo"
    DB_POOL_SIZE: int = 5
    DB_POOL_MAX_OVERFLOW: int = 5
    DB_STATEMENT_TIMEOUT_MS: int = 5000  # hard cap per query at the Postgres level

    # --- Schema introspection cache ---
    SCHEMA_CACHE_TTL_SECONDS: int = 600  # re-introspect at most every 10 min

    # --- SQL safety guardrails ---
    MAX_ROW_LIMIT: int = 200  # hard cap injected into every generated query
    ALLOWED_TABLES: list[str] = [
        "customers",
        "orders",
        "products",
        "payments",
        "employees",
    ]
    MAX_SQL_REPAIR_ATTEMPTS: int = 2  # bounded retries on execution failure

    # --- Conversation / session store ---
    CONVERSATION_TTL_SECONDS: int = 60 * 30  # 30 min of inactivity before eviction
    MAX_ACTIVE_CONVERSATIONS: int = 500

    # --- Rate limiting (protects both the DB and Groq spend) ---
    RATE_LIMIT_PER_MINUTE: int = 20

    # --- Input limits ---
    MAX_QUESTION_LENGTH: int = 500


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
