"""
Response models for Turn Engine API.
"""
from pydantic import BaseModel, Field, field_validator, EmailStr
from typing import Optional, Literal, List


class Coverage(BaseModel):
    """Coverage tracking for required feedback fields."""
    top_task: Optional[str] = Field(default=None, description="What user tried to do today")
    primary_issue: Optional[Literal[
        "none", "billing", "performance", "reliability", "onboarding", 
        "usability", "data_integrations", "permissions", "other"
    ]] = Field(default=None, description="Primary issue category")
    impact_level: Optional[Literal["blocker", "high", "medium", "low"]] = Field(
        default=None, description="Impact severity level"
    )
    time_cost: Optional[str] = Field(default=None, description="Time spent on issue (e.g., '45 min')")
    workarounds: Optional[str] = Field(default=None, description="Workarounds attempted")
    nps_score: Optional[int] = Field(default=None, ge=0, le=10, description="NPS score 0-10")
    nps_why: Optional[str] = Field(default=None, description="Reason for NPS score")
    resolution_pref: Optional[Literal[
        "fix_now", "callback_15min", "email_followup", "leave_feedback_only"
    ]] = Field(default=None, description="Preferred resolution method")
    contact_email: Optional[EmailStr] = Field(default=None, description="Contact email address")
    consent_contact: Optional[bool] = Field(default=None, description="Consent to be contacted")


class PolicyMask(BaseModel):
    """Policy mask for future rule-based actions."""
    escalate: bool = Field(default=False, description="Escalation flag")


class TurnResponse(BaseModel):
    """Response model for POST /turn endpoint."""
    assistant_text: str = Field(
        ..., 
        max_length=240, 
        description="Assistant response (≤240 chars, empathy + 1 question)"
    )
    done: bool = Field(..., description="Whether session is complete")
    coverage: Coverage = Field(..., description="Current coverage state")
    actions: List[Literal["create_ticket", "email_summary"]] = Field(
        default_factory=list, 
        description="Actions to take"
    )
    policy_mask: PolicyMask = Field(
        default_factory=PolicyMask, 
        description="Policy mask for future rules"
    )
    
    @field_validator("assistant_text")
    @classmethod
    def validate_assistant_text(cls, v: str) -> str:
        """Ensure assistant text is not empty and within length limit."""
        if not v.strip():
            raise ValueError("assistant_text cannot be empty")
        return v.strip()


class SessionResponse(BaseModel):
    """Response model for GET /session/{session_id} endpoint."""
    session_id: str = Field(..., description="Session identifier")
    customer_id: str = Field(..., description="Customer identifier")
    coverage: Coverage = Field(..., description="Current coverage state")
    history: List[dict] = Field(default_factory=list, description="Conversation history")
    started_at: str = Field(..., description="Session start timestamp (ISO 8601)")
    updated_at: str = Field(..., description="Last update timestamp (ISO 8601)")
    actions: List[str] = Field(default_factory=list, description="Computed actions")
    done: bool = Field(default=False, description="Whether session is complete")


class HealthResponse(BaseModel):
    """Response model for GET /healthz endpoint."""
    status: Literal["healthy", "unhealthy"] = Field(..., description="Health status")
    redis: bool = Field(..., description="Redis connection status")
    timestamp: str = Field(..., description="Health check timestamp (ISO 8601)")

