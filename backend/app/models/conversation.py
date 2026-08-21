"""In-process domain model for a single text-to-SQL conversation.

A plain dataclass, not a pydantic API schema — this holds internal runtime
state (retry counters, resolved questions) that's never serialized directly
over the wire; `schemas/query.py` defines the actual wire contracts.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class ConversationTurn:
    question: str
    status: str
    sql_query: str | None = None
    answer: str | None = None


@dataclass
class Conversation:
    conversation_id: str
    original_question: str
    awaiting_clarification: bool = False
    clarification_reason: str | None = None
    resolved_question: str | None = None
    turns: list[ConversationTurn] = field(default_factory=list)
    created_at: datetime = field(default_factory=_utcnow)
    last_accessed_at: datetime = field(default_factory=_utcnow)

    def touch(self) -> None:
        self.last_accessed_at = _utcnow()

    def is_expired(self, ttl_seconds: int) -> bool:
        age = (_utcnow() - self.last_accessed_at).total_seconds()
        return age > ttl_seconds

    def record_turn(
        self, question: str, status: str, sql_query: str | None = None, answer: str | None = None
    ) -> None:
        self.turns.append(
            ConversationTurn(question=question, status=status, sql_query=sql_query, answer=answer)
        )
