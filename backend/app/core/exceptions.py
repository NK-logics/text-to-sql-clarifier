"""Domain-specific exceptions, decoupled from HTTP/FastAPI so services stay framework-agnostic."""


class AppError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class LLMConfigurationError(AppError):
    """Raised when required LLM provider configuration (e.g. API key) is missing."""


class StructuredOutputError(AppError):
    """Raised when the LLM's structured output could not be produced/parsed after retries."""


class ConversationNotFoundError(AppError):
    """Raised when a conversation_id does not exist or has expired."""


class SQLValidationError(AppError):
    """Raised when generated SQL fails the safety guardrails (not SELECT-only,
    references a disallowed table, contains multiple statements, etc.)."""


class SQLExecutionError(AppError):
    """Raised when a validated query still fails at the database (syntax error,
    unknown column, timeout, etc.). Carries the raw DB error for repair-retry
    logic — never surface this raw text to the client without sanitizing it."""


class QuestionTooLongError(AppError):
    """Raised when the user's question exceeds the configured length limit."""
