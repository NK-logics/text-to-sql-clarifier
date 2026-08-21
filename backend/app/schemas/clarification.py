from typing import Literal

from pydantic import BaseModel, Field


class ClarificationResult(BaseModel):
    """Structured result returned by the triage model."""

    intent: Literal["read", "write", "unsupported_schema"] = Field(
        description=(
            "Classification of the user's request. "
            "'read' means the requested information can be retrieved from the provided schema. "
            "'write' means the user wants to modify database data or schema. "
            "'unsupported_schema' means the user asks for information that is not represented "
            "by any table or column in the provided database schema."
        )
    )

    is_ambiguous: bool = Field(
        description=(
            "True only when a supported read request has multiple reasonable "
            "SQL interpretations."
        )
    )

    reason: str | None = Field(
        description=(
            "Why the request is ambiguous, unsupported, or otherwise classified. "
            "Null when no explanation is necessary."
        )
    )

    clarification_question: str | None = Field(
        description=(
            "A short clarification question for genuinely ambiguous read requests. "
            "Null for unambiguous reads, write requests, and unsupported-schema requests."
        )
    )