import os

os.environ.setdefault("GROQ_API_KEY", "test-key-for-pytest")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost:5432/testdb")

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app
from app.services import conversation_service


@pytest.fixture(autouse=True)
def clear_caches():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def fresh_conversation_store(monkeypatch):
    """Each test gets an isolated conversation store so tests never leak
    state into each other via the process-wide singleton."""
    store = conversation_service.ConversationStore()
    monkeypatch.setattr(conversation_service, "_conversation_store", store)
    monkeypatch.setattr(conversation_service, "get_conversation_store", lambda: store)
    return store


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
