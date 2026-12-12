"""
Request models for Turn Engine API.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal


class Affect(BaseModel):
    """User affect/emotion indicators."""
    arousal: Literal["low", "med", "high"] = Field(..., description="Arousal level")
    valence: Literal["neg", "neutral", "pos"] = Field(..., description="Emotional valence")


class TurnRequest(BaseModel):
    """Request model for POST /turn endpoint."""
    session_id: str = Field(..., description="Session identifier (UUID-ish)", min_length=1)
    customer_id: str = Field(..., description="Customer identifier", min_length=1)
    mode: Literal["text", "audio", "video"] = Field(default="text", description="Interaction mode")
    user_message: str = Field(..., description="User's message", min_length=1)
    affect: Optional[Affect] = Field(default=None, description="Optional affect indicators")
    
    @field_validator("session_id", "customer_id", "user_message", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        """Strip leading/trailing whitespace from string fields."""
        return v.strip() if isinstance(v, str) else v

