"""Opt-in pytest plug-in for the existing HTTP tests. No network or credentials."""
import os
import socket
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
def local_dependencies(monkeypatch, request):
    def reject_connection(*args, **kwargs):
        raise AssertionError("Outbound connection attempted during an offline test")
    connect = socket.socket.connect
    def local_only(sock, address):
        # Windows asyncio creates its socketpair over the loopback interface.
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return connect(sock, address)
        reject_connection()
    monkeypatch.setattr("socket.socket.connect", local_only)
    monkeypatch.setattr("socket.create_connection", reject_connection)
    # The API smoke tests use a simple response. Provider-boundary tests must
    # exercise the actual adapter and install their own in-memory dependencies.
    if request.path.name != "test_integration.py":
        return
    from src.services.session_service import session_service
    from src.models.session import LLMUpdate
    from src.models.responses import Coverage
    monkeypatch.setattr(session_service, "_client", Store())
    update = LLMUpdate(assistant_text="Can you share more?", updates=Coverage())
    from src.services.turn_service import turn_service
    monkeypatch.setattr(turn_service, "llm_service", AsyncMock(call_llm=AsyncMock(return_value=update)))
