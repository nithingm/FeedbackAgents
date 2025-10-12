"""
Integration tests for Turn Engine API.
"""
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.config import settings
import uuid


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def api_key():
    """Get API key for testing."""
    return settings.turn_api_key


@pytest.fixture
def session_id():
    """Generate unique session ID for testing."""
    return f"test-session-{uuid.uuid4()}"


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/healthz")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "redis" in data
        assert "timestamp" in data


class TestRootEndpoint:
    """Tests for root endpoint."""
    
    def test_root(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Turn Engine"
        assert "endpoints" in data


class TestAuthentication:
    """Tests for API key authentication."""
    
    def test_missing_api_key(self, client, session_id):
        """Test request without API key returns 401."""
        response = client.post(
            "/turn",
            json={
                "session_id": session_id,
                "customer_id": "test-customer",
                "user_message": "test"
            }
        )
        assert response.status_code == 401
        assert "X-Api-Key" in response.json()["detail"]
    
    def test_invalid_api_key(self, client, session_id):
        """Test request with invalid API key returns 401."""
        response = client.post(
            "/turn",
            headers={"X-Api-Key": "invalid-key"},
            json={
                "session_id": session_id,
                "customer_id": "test-customer",
                "user_message": "test"
            }
        )
        assert response.status_code == 401


class TestTurnEndpoint:
    """Tests for /turn endpoint."""
    
    def test_valid_turn_request(self, client, api_key, session_id):
        """Test valid turn request."""
        response = client.post(
            "/turn",
            headers={"X-Api-Key": api_key},
            json={
                "session_id": session_id,
                "customer_id": "test-customer",
                "user_message": "start"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "assistant_text" in data
        assert "done" in data
        assert "coverage" in data
        assert "actions" in data
        assert isinstance(data["done"], bool)
    
    def test_invalid_request_missing_fields(self, client, api_key):
        """Test request with missing required fields."""
        response = client.post(
            "/turn",
            headers={"X-Api-Key": api_key},
            json={
                "session_id": "test"
            }
        )
        assert response.status_code == 400
    
    def test_invalid_mode(self, client, api_key, session_id):
        """Test request with invalid mode."""
        response = client.post(
            "/turn",
            headers={"X-Api-Key": api_key},
            json={
                "session_id": session_id,
                "customer_id": "test-customer",
                "mode": "invalid",
                "user_message": "test"
            }
        )
        assert response.status_code == 400


class TestSessionEndpoint:
    """Tests for /session endpoints."""
    
    def test_get_nonexistent_session(self, client, api_key):
        """Test getting a session that doesn't exist."""
        response = client.get(
            "/session/nonexistent-session",
            headers={"X-Api-Key": api_key}
        )
        assert response.status_code == 404
    
    def test_delete_nonexistent_session(self, client, api_key):
        """Test deleting a session that doesn't exist."""
        response = client.delete(
            "/session/nonexistent-session",
            headers={"X-Api-Key": api_key}
        )
        assert response.status_code == 404
    
    def test_session_lifecycle(self, client, api_key, session_id):
        """Test complete session lifecycle: create, get, delete."""
        # Create session with first turn
        create_response = client.post(
            "/turn",
            headers={"X-Api-Key": api_key},
            json={
                "session_id": session_id,
                "customer_id": "test-customer",
                "user_message": "start"
            }
        )
        assert create_response.status_code == 200
        
        # Get session
        get_response = client.get(
            f"/session/{session_id}",
            headers={"X-Api-Key": api_key}
        )
        assert get_response.status_code == 200
        session_data = get_response.json()
        assert session_data["session_id"] == session_id
        assert session_data["customer_id"] == "test-customer"
        assert len(session_data["history"]) > 0
        
        # Delete session
        delete_response = client.delete(
            f"/session/{session_id}",
            headers={"X-Api-Key": api_key}
        )
        assert delete_response.status_code == 200
        
        # Verify session is deleted
        get_after_delete = client.get(
            f"/session/{session_id}",
            headers={"X-Api-Key": api_key}
        )
        assert get_after_delete.status_code == 404


class TestConversationFlow:
    """Tests for multi-turn conversation flow."""
    
    def test_greeting_response(self, client, api_key, session_id):
        """Test that greeting gets appropriate first response."""
        response = client.post(
            "/turn",
            headers={"X-Api-Key": api_key},
            json={
                "session_id": session_id,
                "customer_id": "test-customer",
                "user_message": "hello"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["assistant_text"]) > 0
        assert data["done"] is False
    
    def test_multiple_turns(self, client, api_key, session_id):
        """Test multiple turns in a conversation."""
        messages = [
            "start",
            "I was trying to export data",
            "The export kept failing"
        ]
        
        for i, message in enumerate(messages):
            response = client.post(
                "/turn",
                headers={"X-Api-Key": api_key},
                json={
                    "session_id": session_id,
                    "customer_id": "test-customer",
                    "user_message": message
                }
            )
            assert response.status_code == 200
            data = response.json()
            assert "assistant_text" in data
            
            # Verify session history grows
            session_response = client.get(
                f"/session/{session_id}",
                headers={"X-Api-Key": api_key}
            )
            session_data = session_response.json()
            # Each turn adds 2 entries (user + assistant)
            expected_history_length = (i + 1) * 2
            assert len(session_data["history"]) == expected_history_length

