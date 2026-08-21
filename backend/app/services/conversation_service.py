"""In-memory conversation store. Same rationale as the equivalent component
in the chat-with-website project: a process-local dict is fine for a
single-instance deployment, and this class is the one place you'd swap for
Redis if this needed to scale horizontally — nothing else in the app talks
to conversation state except through this interface.
"""

import logging
import threading
import uuid

from app.core.config import get_settings
from app.core.exceptions import ConversationNotFoundError
from app.models.conversation import Conversation

logger = logging.getLogger(__name__)


class ConversationStore:
    def __init__(self) -> None:
        self._conversations: dict[str, Conversation] = {}
        self._lock = threading.Lock()

    def create(self, original_question: str) -> Conversation:
        settings = get_settings()
        with self._lock:
            self._evict_expired_locked(settings.CONVERSATION_TTL_SECONDS)

            if len(self._conversations) >= settings.MAX_ACTIVE_CONVERSATIONS:
                oldest_id = min(
                    self._conversations, key=lambda cid: self._conversations[cid].last_accessed_at
                )
                logger.info("Conversation capacity reached, evicting oldest id=%s", oldest_id)
                del self._conversations[oldest_id]

            conversation_id = str(uuid.uuid4())
            conversation = Conversation(conversation_id=conversation_id, original_question=original_question)
            self._conversations[conversation_id] = conversation
            return conversation

    def get(self, conversation_id: str) -> Conversation:
        settings = get_settings()
        with self._lock:
            conversation = self._conversations.get(conversation_id)
            if conversation is None or conversation.is_expired(settings.CONVERSATION_TTL_SECONDS):
                self._conversations.pop(conversation_id, None)
                raise ConversationNotFoundError(
                    f"Conversation '{conversation_id}' not found or expired."
                )
            conversation.touch()
            return conversation

    def try_get(self, conversation_id: str) -> Conversation | None:
        try:
            return self.get(conversation_id)
        except ConversationNotFoundError:
            return None

    def save(self, conversation: Conversation) -> None:
        with self._lock:
            self._conversations[conversation.conversation_id] = conversation

    def _evict_expired_locked(self, ttl_seconds: int) -> None:
        expired = [cid for cid, c in self._conversations.items() if c.is_expired(ttl_seconds)]
        for cid in expired:
            del self._conversations[cid]
        if expired:
            logger.info("Evicted %d expired conversation(s)", len(expired))


_conversation_store = ConversationStore()


def get_conversation_store() -> ConversationStore:
    return _conversation_store
