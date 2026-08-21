from typing import Annotated

from fastapi import Depends

from app.services.conversation_service import ConversationStore, get_conversation_store

ConversationStoreDep = Annotated[ConversationStore, Depends(get_conversation_store)]
