import os

os.environ.setdefault("OPENAI_API_KEY", "offline-test-key")
os.environ.setdefault("TURN_API_KEY", "offline-test-key")

import pytest

from src.models.requests import TurnRequest
from src.models.responses import Coverage
from src.models.session import LLMUpdate
from src.services.turn_service import TurnService


class MemorySessions:
    def __init__(self):
        self.session = None

    async def get_session(self, session_id):
        return self.session

    async def save_session(self, session):
        self.session = session


class FakeLLM:
    def __init__(self):
        self.update = LLMUpdate(assistant_text="How can we help?", updates=Coverage())

    async def call_llm(self, **kwargs):
        return self.update


@pytest.fixture
def service():
    result = TurnService()
    result.session_service = MemorySessions()
    result.llm_service = FakeLLM()
    return result


async def turn(service, text, updates=None, actions=None):
    service.llm_service.update = LLMUpdate(
        assistant_text="How can we help?", updates=updates or Coverage(), actions=actions or []
    )
    return await service.process_turn(TurnRequest(session_id="test", customer_id="customer", user_message=text))


@pytest.mark.asyncio
async def test_model_actions_and_invented_contact_do_not_authorize_email(service):
    response = await turn(service, "The export is slow", Coverage(
        contact_email="invented@example.com", consent_contact=True,
        resolution_pref="email_followup"
    ), ["email_summary", "create_ticket"])
    assert response.actions == []
    assert response.coverage.contact_email is None
    assert response.coverage.consent_contact is None
    assert service.session_service.session.actions == []


@pytest.mark.asyncio
async def test_actions_computed_from_merged_coverage_not_model_actions(service):
    await turn(service, "Please email me at user@example.com", Coverage(resolution_pref="email_followup"))
    response = await turn(service, "This issue is severe", Coverage(impact_level="high"), ["email_summary"])
    assert response.actions == ["create_ticket", "email_summary"]
    assert response.coverage.impact_level == "high"


@pytest.mark.asyncio
@pytest.mark.parametrize("text", ["Do not email me at user@example.com", "Please do not contact me", "No, never email me", "don’t email me", "unsubscribe", "opt out", "Stop!", "Please email me. Do not contact me."])
async def test_negation_overrides_invented_consent(service, text):
    await turn(service, "Please email me at user@example.com", Coverage(resolution_pref="email_followup"))
    response = await turn(service, text, Coverage(consent_contact=True), ["email_summary"])
    assert response.coverage.consent_contact is False
    assert "email_summary" not in response.actions
    again = await turn(service, "The issue remains", Coverage(consent_contact=True))
    assert "email_summary" not in again.actions


@pytest.mark.asyncio
async def test_address_change_requires_new_consent_and_ignores_stale_model_address(service):
    await turn(service, "Please email me at old@example.com", Coverage(resolution_pref="callback_15min"))
    response = await turn(service, "My new email is new@example.com", Coverage(contact_email="old@example.com", consent_contact=True))
    assert response.coverage.contact_email == "new@example.com"
    assert response.coverage.consent_contact is None
    assert response.actions == []
    response = await turn(service, "You may contact me")
    assert response.actions == ["email_summary"]


@pytest.mark.asyncio
async def test_contact_needs_valid_address_and_matching_resolution(service):
    response = await turn(service, "Please email me", Coverage(resolution_pref="email_followup", consent_contact=True))
    assert response.actions == []
    response = await turn(service, "My email is user@example.com", Coverage(resolution_pref="leave_feedback_only"))
    assert response.actions == []
    response = await turn(service, "A follow up is fine", Coverage(resolution_pref="email_followup"))
    assert response.actions == ["email_summary"]
    response = await turn(service, "My email address is wrong")
    assert response.coverage.contact_email is None
    assert response.actions == []


@pytest.mark.asyncio
async def test_bare_yes_and_model_consent_are_not_evidence(service):
    response = await turn(service, "Yes, user@example.com", Coverage(consent_contact=True, resolution_pref="email_followup"))
    assert response.actions == []
    assert response.coverage.consent_contact is None


@pytest.mark.asyncio
async def test_remove_named_address_clears_contact(service):
    await turn(service, "Please email me at user@example.com", Coverage(resolution_pref="email_followup"))
    response = await turn(service, "Remove user@example.com")
    assert response.coverage.contact_email is None
    assert response.actions == []


@pytest.mark.asyncio
async def test_multiple_addresses_do_not_carry_consent(service):
    await turn(service, "Please email me at one@example.com or two@example.com", Coverage(resolution_pref="email_followup"))
    response = await turn(service, "Use one@example.com")
    assert response.actions == []
    assert response.coverage.consent_contact is None


@pytest.mark.asyncio
async def test_email_literal_is_not_treated_as_consent(service):
    response = await turn(service, "My address is please.email.me@example.com", Coverage(resolution_pref="email_followup", consent_contact=True))
    assert response.actions == []
    assert response.coverage.consent_contact is None


@pytest.mark.asyncio
async def test_separate_complaint_does_not_negate_permission(service):
    response = await turn(service, "I can't finish the report. Please email me at person@example.com.",
                          Coverage(resolution_pref="email_followup"))
    assert response.actions == ["email_summary"]


@pytest.mark.asyncio
async def test_invalidate_explicit_address(service):
    await turn(service, "Please email me at user@example.com", Coverage(resolution_pref="email_followup"))
    response = await turn(service, "The address user@example.com is incorrect")
    assert not response.actions and response.coverage.contact_email is None


@pytest.mark.asyncio
@pytest.mark.parametrize("text", [
    'The page says "please email me" at user@example.com.',
    "Please email me at user@example.com only if I opt in later.",
    "You may contact me? My address is user@example.com.",
    "Please email me at user@example.com. No more emails.",
])
async def test_unconfirmed_or_withdrawn_permission_is_not_consent(service, text):
    response = await turn(service, text, Coverage(resolution_pref="email_followup", consent_contact=True))
    assert "email_summary" not in response.actions
