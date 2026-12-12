import json
import os
import threading
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

os.environ.setdefault("OPENAI_API_KEY", "offline-test-key")
os.environ.setdefault("TURN_API_KEY", "offline-test-key")

from src.config import settings
from src.models.responses import Coverage
from src.services.llm_service import LLMResponseError, LLMService, LLMServiceError


PRIVATE_OUTPUT = "private-model-output@example.com"
GOOD_JSON = json.dumps({"assistant_text": "How many invoices were affected?", "updates": {}})


@pytest.fixture
def service():
    llm = LLMService(api_key="offline-test-key")
    llm.retry_delay = 0
    yield llm
    llm.client.close()


def response(content, usage=True):
    message = SimpleNamespace(content=content)
    tokens = SimpleNamespace(prompt_tokens=12, completion_tokens=8) if usage else None
    return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=tokens)


def install_replies(monkeypatch, service, *replies):
    remaining = iter(replies)
    calls = []

    def create(**options):
        calls.append((threading.get_ident(), options))
        result = next(remaining)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(service.client.chat.completions, "create", create)
    return calls


async def call(service):
    return await service.call_llm(
        session_id="test-session",
        customer_id="test-customer",
        coverage=Coverage(),
        user_message="The invoice is wrong.",
    )


def upstream_request():
    return httpx.Request("POST", "https://api.example.com/chat/completions")


def provider_error(status, code=None, headers=None):
    reply = httpx.Response(status, request=upstream_request(), headers=headers)
    return APIStatusError(PRIVATE_OUTPUT, response=reply, body={"code": code})


@pytest.mark.asyncio
@pytest.mark.parametrize(("content", "correction"), [
    ("{" + PRIVATE_OUTPUT, "invalid JSON"),
    (None, "invalid JSON"),
    ("[]", "did not match the schema"),
    (json.dumps({"assistant_text": "A question?", "updates": {"impact_level": PRIVATE_OUTPUT}}),
     "did not match the schema"),
])
async def test_corrects_invalid_output_without_sending_it_back(monkeypatch, service, content, correction):
    calls = install_replies(monkeypatch, service, response(content), response(GOOD_JSON, usage=False))

    update = await call(service)

    assert update.assistant_text == "How many invoices were affected?"
    assert service.client.max_retries == 0
    assert len(calls) == 2
    assert all(thread_id != threading.get_ident() for thread_id, _ in calls)
    original, retried = (options["messages"] for _, options in calls)
    assert retried[:-1] == original
    assert correction in retried[-1]["content"]
    assert PRIVATE_OUTPUT not in json.dumps(retried)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [
    APITimeoutError(upstream_request()),
    APIConnectionError(message=PRIVATE_OUTPUT, request=upstream_request()),
    provider_error(408), provider_error(409), provider_error(429), provider_error(503),
])
async def test_transient_provider_failure_retries_the_original_request(monkeypatch, service, failure):
    calls = install_replies(monkeypatch, service, failure, response(GOOD_JSON))

    assert (await call(service)).assistant_text == "How many invoices were affected?"
    assert len(calls) == 2
    assert calls[0][1] == calls[1][1]


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [
    provider_error(400), provider_error(401), provider_error(403),
    provider_error(429, "insufficient_quota"),
    provider_error(503, headers={"x-should-retry": "false"}),
])
async def test_terminal_provider_failures_never_retry(monkeypatch, service, failure):
    calls = install_replies(monkeypatch, service, failure)

    with pytest.raises(LLMServiceError) as error:
        await call(service)

    assert len(calls) == 1
    assert error.value.reason == "provider_error"
    assert PRIVATE_OUTPUT not in str(error.value)
    assert error.value.__context__ is None


@pytest.mark.asyncio
@pytest.mark.parametrize(("second", "error_class", "reason"), [
    (response("{" + PRIVATE_OUTPUT), LLMResponseError, "invalid_json"),
    (response(json.dumps({"updates": {"impact_level": PRIVATE_OUTPUT}})), LLMResponseError, "invalid_schema"),
    (provider_error(503), LLMServiceError, "provider_unavailable"),
])
async def test_mixed_failures_share_one_retry_and_never_log_bodies(monkeypatch, service, caplog, second, error_class, reason):
    calls = install_replies(monkeypatch, service, response("{" + PRIVATE_OUTPUT), second)

    with caplog.at_level("INFO"), pytest.raises(error_class) as error:
        await call(service)

    assert len(calls) == 2
    assert error.value.reason == reason
    assert PRIVATE_OUTPUT not in str(error.value)
    assert error.value.__context__ is None
    records = [record for record in caplog.records if getattr(record, "event", None) == "llm_call"]
    assert [record.error for record in records] == ["invalid_json", reason]
    assert [record.attempt for record in records] == [1, 2]
    assert records[0].tokens_out == 8
    assert all(PRIVATE_OUTPUT not in repr(vars(record)) for record in records)


@pytest.mark.asyncio
@pytest.mark.parametrize(("configured", "requests_expected"), [(0, 1), (4, 2)])
async def test_retry_budget_caps_actual_sdk_requests(monkeypatch, configured, requests_expected):
    monkeypatch.setattr(settings, "llm_max_retries", configured)
    requests = []

    def outage(request):
        requests.append(request)
        return httpx.Response(503, json={"error": {"message": PRIVATE_OUTPUT}})

    with httpx.Client(transport=httpx.MockTransport(outage)) as transport:
        sdk = OpenAI(api_key="offline-test-key", http_client=transport, max_retries=4)
        service = LLMService(client=sdk)
        service.retry_delay = 0
        with pytest.raises(LLMServiceError) as error:
            await call(service)

    assert len(requests) == requests_expected
    assert error.value.reason == "provider_unavailable"
    assert PRIVATE_OUTPUT not in str(error.value)
