import json
import pytest
from pydantic import ValidationError
from lab.conversation import OUTPUT, record
from src.models.requests import TurnRequest
from src.models.session import ConversationTurn
from src.services.action_policy import contact_evidence


def test_session_conflict_and_consent_reversal():
    turns = record()
    assert turns == json.loads(OUTPUT.read_text(encoding="utf-8"))
    grant, conflict, refusal, followup = turns
    assert grant['actions'] == ['create_ticket', 'email_summary']
    assert conflict['status'] == 409 and conflict['provider_calls'] == 0
    assert not conflict['saved'] and not conflict['actions']
    assert conflict['detail'] == 'Session conflict. Start a new session.'
    for turn in (refusal, followup):
        assert turn['status'] == 200 and turn['saved']
        assert turn['proposed_consent'] and turn['verified_consent'] is False
        assert turn['actions'] == ['create_ticket']


@pytest.mark.parametrize('message', ['Please stop contacting me.', 'Stop emailing me!',
                                     'No, thanks.', 'Do not keep sending updates.',
                                     'Stop following up', 'Stop messaging me'])
def test_refusal_overrides_an_earlier_opt_in(message):
    history = [ConversationTurn(role='user', content=text, timestamp='2026-01-01T00:00:00Z')
               for text in ['Please email me at lee@example.org', message]]
    assert contact_evidence(history) == ('lee@example.org', False)


@pytest.mark.parametrize('key', ['session_id', 'customer_id', 'user_message'])
def test_blank_identifiers_and_messages(key):
    request = dict(session_id='session', customer_id='customer', user_message='hello')
    request[key] = '   '
    with pytest.raises(ValidationError):
        TurnRequest(**request)
