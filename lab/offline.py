"""Opt-in pytest plug-in for the existing HTTP tests. No network or credentials."""
import os
from unittest.mock import AsyncMock
import pytest

os.environ.update(OPENAI_API_KEY="fixture-only", TURN_API_KEY="fixture-only")

class Store(dict):
    def ping(self):
        return True
    def setex(self, key, ttl, data):
        self[key] = data
    def exists(self, key):
        return int(key in self)
    def delete(self, key):
        return int(self.pop(key, None) is not None)

@pytest.fixture(autouse=True)
def local_dependencies(monkeypatch):
    from src.services.session_service import session_service
    from src.services.llm_service import llm_service
    from src.models.session import LLMUpdate
    from src.models.responses import Coverage
    monkeypatch.setattr(session_service, "_client", Store())
    update = LLMUpdate(assistant_text="Can you share more?", updates=Coverage())
    monkeypatch.setattr(llm_service, "call_llm", AsyncMock(return_value=update))
