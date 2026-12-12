"""Exercise /turn through the real model adapter without network access."""
from types import SimpleNamespace
from unittest.mock import Mock
import httpx
import pytest
from fastapi.testclient import TestClient
from openai import APITimeoutError, BadRequestError
from src.main import app
from src.config import settings
from src.services.llm_service import LLMService
from src.services.turn_service import turn_service
from src.services.session_service import session_service
from lab.offline import Store


@pytest.mark.parametrize("status,attempts", [(503, 2), (422, 2), (502, 1)])
def test_no_persistence_or_response_leak_on_provider_failure(monkeypatch, status, attempts):
    store = Store()
    monkeypatch.setattr(session_service, "_client", store)
    llm = LLMService(api_key="unused")
    llm.retry_delay = 0
    create = Mock()
    request = httpx.Request("POST", "https://fixture.invalid")
    secret = "sensitive-model-detail"
    if status == 503:
        create.side_effect = APITimeoutError(request=request)
    elif status == 502:
        create.side_effect = BadRequestError(secret, response=httpx.Response(400, request=request), body=None)
    else:
        create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=secret))],
            usage=SimpleNamespace(prompt_tokens=0, completion_tokens=0))
    monkeypatch.setattr(llm.client.chat.completions, "create", create)
    monkeypatch.setattr(turn_service, "llm_service", llm)
    response = TestClient(app).post("/turn", headers={"X-Api-Key": settings.turn_api_key},
        json={"session_id":"fault","customer_id":"synthetic","user_message":"My export is stuck."})
    assert response.status_code == status
    assert secret not in response.text
    assert create.call_count == attempts
    assert not store
