"""
Core turn processing logic for Turn Engine.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from src.models.requests import TurnRequest, Affect
from src.models.responses import TurnResponse, Coverage, PolicyMask
from src.models.session import SessionState, ConversationTurn
from src.services.session_service import session_service
from src.services.llm_service import llm_service
from src.services.action_policy import contact_evidence
from src.utils.validation import (
    is_greeting,
    validate_email_address,
    extract_nps_score,
    enforce_assistant_text_constraints,
    count_questions
)
import logging

logger = logging.getLogger(__name__)


class SessionCustomerConflict(Exception):
    """A stored conversation belongs to a different customer."""


class TurnService:
    """Service for processing conversational turns."""
    
    def __init__(self):
        """Initialize turn service."""
        self.session_service = session_service
        self.llm_service = llm_service
    
    def _is_coverage_complete(self, coverage: Coverage) -> bool:
        """
        Check if all required coverage fields are filled.
        
        Args:
            coverage: Coverage object to check
            
        Returns:
            True if all fields are non-null and valid
        """
        required_fields = [
            coverage.top_task,
            coverage.primary_issue,
            coverage.impact_level,
            coverage.time_cost,
            coverage.workarounds,
            coverage.nps_score,
            coverage.nps_why,
            coverage.resolution_pref,
            coverage.contact_email,
            coverage.consent_contact
        ]
        
        return all(field is not None for field in required_fields)
    
    def _compute_actions(self, coverage: Coverage) -> List[str]:
        """
        Compute actions based on coverage state.
        
        Args:
            coverage: Current coverage state
            
        Returns:
            List of actions to take
        """
        actions = []
        
        # Add create_ticket if impact_level ∈ {blocker, high} OR nps_score ≤ 6
        if coverage.impact_level in ["blocker", "high"]:
            actions.append("create_ticket")
        elif coverage.nps_score is not None and coverage.nps_score <= 6:
            actions.append("create_ticket")
        
        # Add email_summary if resolution_pref ∈ {callback_15min, email_followup} AND consent_contact == true
        if (coverage.resolution_pref in ["callback_15min", "email_followup"] and 
            coverage.consent_contact is True and
            coverage.contact_email and validate_email_address(coverage.contact_email)):
            actions.append("email_summary")
        
        return actions
    
    def _normalize_coverage_updates(self, coverage: Coverage) -> Coverage:
        """
        Normalize coverage fields using validation rules.
        
        Args:
            coverage: Coverage with potential updates
            
        Returns:
            Normalized coverage
        """
        # Coverage already validates the issue and impact enums. Running
        # free-text keyword matching again can turn "high" into "medium".
        
        # Validate email
        if coverage.contact_email:
            validated_email = validate_email_address(coverage.contact_email)
            coverage.contact_email = validated_email
        
        # Ensure nps_score is in range
        if coverage.nps_score is not None:
            coverage.nps_score = max(0, min(10, coverage.nps_score))
        
        return coverage
    
    def _merge_coverage(self, current: Coverage, updates: Coverage) -> Coverage:
        """
        Merge coverage updates into current coverage.
        
        Args:
            current: Current coverage state
            updates: Coverage updates from LLM
            
        Returns:
            Merged coverage
        """
        # Get current coverage as dict
        current_dict = current.model_dump()
        
        # Get updates as dict (exclude None values)
        updates_dict = updates.model_dump(exclude_none=True)
        
        # Merge updates into current
        current_dict.update(updates_dict)
        
        # Create new Coverage object
        merged = Coverage(**current_dict)
        
        # Normalize the merged coverage
        return self._normalize_coverage_updates(merged)
    
    async def _handle_first_turn(
        self,
        session: SessionState,
        user_message: str
    ) -> TurnResponse:
        """
        Handle the first turn of a conversation.
        
        Args:
            session: Session state
            user_message: User's message
            
        Returns:
            TurnResponse with intro and first question
        """
        # Add user message to history
        now = datetime.utcnow().isoformat() + "Z"
        session.history.append(ConversationTurn(
            role="user",
            content=user_message,
            timestamp=now
        ))
        
        # Create intro response
        assistant_text = "Hi! I'm here to help gather your feedback. What were you trying to accomplish today?"
        
        # Add assistant message to history
        session.history.append(ConversationTurn(
            role="assistant",
            content=assistant_text,
            timestamp=now
        ))
        
        # Update session
        session.updated_at = now
        await self.session_service.save_session(session)
        
        return TurnResponse(
            assistant_text=assistant_text,
            done=False,
            coverage=session.coverage,
            actions=[],
            policy_mask=PolicyMask()
        )
    
    async def process_turn(self, request: TurnRequest) -> TurnResponse:
        """
        Process a conversational turn.
        
        Args:
            request: Turn request
            
        Returns:
            Turn response
        """
        # Load or create session
        session = await self.session_service.get_session(request.session_id)
        if session is not None and session.customer_id != request.customer_id:
            raise SessionCustomerConflict()
        
        if session is None:
            # Create new session
            session = SessionState.create_new(
                session_id=request.session_id,
                customer_id=request.customer_id
            )
            logger.info(f"Created new session: {request.session_id}")
        
        # Check if this is the first message
        if len(session.history) == 0 and is_greeting(request.user_message):
            return await self._handle_first_turn(session, request.user_message)
        
        # Add user message to history
        now = datetime.utcnow().isoformat() + "Z"
        session.history.append(ConversationTurn(
            role="user",
            content=request.user_message,
            timestamp=now
        ))
        
        # Prepare affect data
        affect_dict = request.affect.model_dump() if request.affect else None
        
        # Call LLM
        llm_update = await self.llm_service.call_llm(
            session_id=request.session_id,
            customer_id=request.customer_id,
            coverage=session.coverage,
            user_message=request.user_message,
            affect=affect_dict
        )
        
        # Contact details and consent must be grounded in the user's statements,
        # not the model's interpretation or legacy unverified session fields.
        prior_refusal = session.coverage.consent_contact is False
        session.coverage = self._merge_coverage(session.coverage, llm_update.updates)
        session.coverage.contact_email, session.coverage.consent_contact = contact_evidence(session.history)
        if prior_refusal and contact_evidence(session.history[-1:])[1] is not True:
            session.coverage.consent_contact = False
        # A model-detected refusal can only make the decision more restrictive.
        if llm_update.updates.consent_contact is False:
            session.coverage.consent_contact = False
        
        # Enforce assistant text constraints
        assistant_text = enforce_assistant_text_constraints(llm_update.assistant_text)
        
        # Check if coverage is complete
        done = self._is_coverage_complete(session.coverage)
        
        # Model-suggested actions are untrusted; always apply the local policy.
        actions = self._compute_actions(session.coverage)
        
        # Add assistant message to history
        session.history.append(ConversationTurn(
            role="assistant",
            content=assistant_text,
            timestamp=now
        ))
        
        # Update session state
        session.done = done
        session.actions = actions
        session.updated_at = now
        
        # Save session
        await self.session_service.save_session(session)
        
        return TurnResponse(
            assistant_text=assistant_text,
            done=done,
            coverage=session.coverage,
            actions=actions,
            policy_mask=PolicyMask()
        )


# Global turn service instance
turn_service = TurnService()

