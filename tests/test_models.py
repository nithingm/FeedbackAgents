"""
Tests for Pydantic models.
"""
import pytest
from pydantic import ValidationError
from src.models.requests import TurnRequest, Affect
from src.models.responses import Coverage, TurnResponse, PolicyMask
from src.models.session import SessionState, ConversationTurn


class TestTurnRequest:
    """Tests for TurnRequest model."""
    
    def test_valid_request(self):
        request = TurnRequest(
            session_id="test-session-123",
            customer_id="customer-456",
            mode="text",
            user_message="I have a problem"
        )
        assert request.session_id == "test-session-123"
        assert request.customer_id == "customer-456"
        assert request.mode == "text"
        assert request.user_message == "I have a problem"
    
    def test_with_affect(self):
        request = TurnRequest(
            session_id="test-session",
            customer_id="customer",
            user_message="Help",
            affect=Affect(arousal="high", valence="neg")
        )
        assert request.affect.arousal == "high"
        assert request.affect.valence == "neg"
    
    def test_default_mode(self):
        request = TurnRequest(
            session_id="test",
            customer_id="customer",
            user_message="Hello"
        )
        assert request.mode == "text"
    
    def test_invalid_mode(self):
        with pytest.raises(ValidationError):
            TurnRequest(
                session_id="test",
                customer_id="customer",
                mode="invalid",
                user_message="Hello"
            )
    
    def test_missing_required_fields(self):
        with pytest.raises(ValidationError):
            TurnRequest(session_id="test")


class TestCoverage:
    """Tests for Coverage model."""
    
    def test_empty_coverage(self):
        coverage = Coverage()
        assert coverage.top_task is None
        assert coverage.primary_issue is None
        assert coverage.nps_score is None
    
    def test_full_coverage(self):
        coverage = Coverage(
            top_task="Export data",
            primary_issue="performance",
            impact_level="high",
            time_cost="30 min",
            workarounds="None",
            nps_score=5,
            nps_why="Too slow",
            resolution_pref="fix_now",
            contact_email="user@example.com",
            consent_contact=True
        )
        assert coverage.top_task == "Export data"
        assert coverage.nps_score == 5
    
    def test_invalid_nps_score(self):
        with pytest.raises(ValidationError):
            Coverage(nps_score=15)  # Out of range
    
    def test_invalid_primary_issue(self):
        with pytest.raises(ValidationError):
            Coverage(primary_issue="invalid_issue")


class TestTurnResponse:
    """Tests for TurnResponse model."""
    
    def test_valid_response(self):
        response = TurnResponse(
            assistant_text="How can I help you?",
            done=False,
            coverage=Coverage(),
            actions=["create_ticket"],
            policy_mask=PolicyMask()
        )
        assert response.assistant_text == "How can I help you?"
        assert response.done is False
        assert "create_ticket" in response.actions
    
    def test_assistant_text_too_long(self):
        with pytest.raises(ValidationError):
            TurnResponse(
                assistant_text="A" * 300,  # Exceeds 240 chars
                done=False,
                coverage=Coverage()
            )
    
    def test_empty_assistant_text(self):
        with pytest.raises(ValidationError):
            TurnResponse(
                assistant_text="",
                done=False,
                coverage=Coverage()
            )


class TestSessionState:
    """Tests for SessionState model."""
    
    def test_create_new_session(self):
        session = SessionState.create_new(
            session_id="test-123",
            customer_id="customer-456"
        )
        assert session.session_id == "test-123"
        assert session.customer_id == "customer-456"
        assert len(session.history) == 0
        assert session.done is False
        assert session.started_at is not None
    
    def test_session_with_history(self):
        session = SessionState.create_new("test", "customer")
        session.history.append(ConversationTurn(
            role="user",
            content="Hello",
            timestamp="2024-01-01T00:00:00Z"
        ))
        assert len(session.history) == 1
        assert session.history[0].role == "user"

