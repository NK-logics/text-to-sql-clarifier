import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import ConversationStoreDep
from app.core.exceptions import ConversationNotFoundError, LLMConfigurationError, StructuredOutputError
from app.core.rate_limit import limiter
from app.core.security import require_api_key
from app.schemas.query import (
    ConversationHistoryResponse,
    ConversationHistoryTurn,
    QueryRequest,
    QueryResponse,
)
from app.services.orchestrator import handle_query

logger = logging.getLogger(__name__)
router = APIRouter(tags=["query"], dependencies=[Depends(require_api_key)])


@router.post("/query", response_model=QueryResponse)
@limiter.limit("20/minute")
async def submit_query(
    request: Request,  # required positional arg for slowapi's rate limiter
    payload: QueryRequest,
    store: ConversationStoreDep,
) -> QueryResponse:
    try:
        return await handle_query(
            question=payload.question,
            conversation_id=payload.conversation_id,
            store=store,
        )
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message) from exc
    except StructuredOutputError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error handling query")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing your question.",
        ) from exc


@router.get("/query/{conversation_id}/history", response_model=ConversationHistoryResponse)
def get_conversation_history(conversation_id: str, store: ConversationStoreDep) -> ConversationHistoryResponse:
    try:
        conversation = store.get(conversation_id)
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc

    turns = [
        ConversationHistoryTurn(
            question=t.question, status=t.status, sql_query=t.sql_query, answer=t.answer
        )
        for t in conversation.turns
    ]
    return ConversationHistoryResponse(conversation_id=conversation_id, turns=turns)
