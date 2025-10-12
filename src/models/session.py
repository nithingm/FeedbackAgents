"""
Session state models for Turn Engine.
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from datetime import datetime
from src.models.responses import Coverage


class ConversationTurn(BaseModel):
    """A single turn in the conversation."""
    role: str = Field(..., description="Role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: str = Field(..., description="Turn timestamp (ISO 8601)")


class SessionState(BaseModel):
    """Complete session state stored in Redis."""
    session_id: str = Field(..., description="Session identifier")
    customer_id: str = Field(..., description="Customer identifier")
    coverage: Coverage = Field(default_factory=Coverage, description="Coverage tracking")
    history: List[ConversationTurn] = Field(default_factory=list, description="Conversation history")
    started_at: str = Field(..., description="Session start timestamp (ISO 8601)")
    updated_at: str = Field(..., description="Last update timestamp (ISO 8601)")
    actions: List[str] = Field(default_factory=list, description="Computed actions")
    done: bool = Field(default=False, description="Whether session is complete")
    
    @classmethod
    def create_new(cls, session_id: str, customer_id: str) -> "SessionState":
        """Create a new session state."""
        now = datetime.utcnow().isoformat() + "Z"
        return cls(
            session_id=session_id,
            customer_id=customer_id,
            started_at=now,
            updated_at=now
        )


class LLMUpdate(BaseModel):
    """LLM response structure for coverage updates."""
    assistant_text: str = Field(..., description="Assistant response text")
    updates: Coverage = Field(..., description="Coverage field updates")
    done: bool = Field(default=False, description="Whether session is complete")
    actions: List[str] = Field(default_factory=list, description="Actions to take")

