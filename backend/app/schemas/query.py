from typing import Any, Literal

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500, description="Natural-language question")
    conversation_id: str | None = Field(
        default=None,
        description="Pass back the conversation_id from a previous response to continue "
        "that conversation (e.g. to answer a clarification question).",
    )


QueryStatus = Literal["clarification_needed", "answered", "error"]


class QueryResponse(BaseModel):
    conversation_id: str
    status: QueryStatus

    # Populated when status == "clarification_needed"
    clarification_question: str | None = None

    # Populated when status == "answered"
    sql_query: str | None = None
    sql_explanation: str | None = None
    answer: str | None = None
    rows: list[dict[str, Any]] | None = None
    row_count: int | None = None
    truncated: bool = False

    # Populated when status == "error"
    error: str | None = None


class ConversationHistoryTurn(BaseModel):
    question: str
    status: QueryStatus
    sql_query: str | None = None
    answer: str | None = None


class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    turns: list[ConversationHistoryTurn]
