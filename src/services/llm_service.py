"""
OpenAI LLM service with retry logic and circuit breaker.
"""
import json
import time
from typing import Dict, Any, Optional
from openai import OpenAI, APIError, APITimeoutError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.config import settings
from src.models.session import LLMUpdate
from src.models.responses import Coverage
from src.utils.logging import log_llm_call, log_error
import logging

logger = logging.getLogger(__name__)


class LLMService:
    """Service for interacting with OpenAI LLM."""
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize LLM service.
        
        Args:
            api_key: OpenAI API key (defaults to settings.openai_api_key)
            model: Model name (defaults to settings.model)
        """
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.model
        self.temperature = settings.temperature
        self.max_tokens = settings.max_tokens
        self.timeout = settings.llm_timeout
        self.client = OpenAI(api_key=self.api_key, timeout=self.timeout)
    
    def _build_system_prompt(
        self,
        customer_id: str,
        coverage: Coverage,
        last_user_message: str,
        affect: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Build system prompt for LLM.
        
        Args:
            customer_id: Customer identifier
            coverage: Current coverage state
            last_user_message: Last user message
            affect: Optional affect data
            
        Returns:
            System prompt string
        """
        coverage_json = coverage.model_dump_json(exclude_none=False, indent=2)
        affect_json = json.dumps(affect, indent=2) if affect else "{}"
        
        return f"""You are ACME's Empathetic Feedback Assistant.
Collect feedback conversationally, ONE question per turn, then stop when all fields are filled.

TONE & POLICY
- Warm, concise, respectful.
- Briefly acknowledge/summarize the user's last point, then ask ONE question.
- No roadmap promises, no payment/card info, avoid unexplained jargon.

REQUIRED COVERAGE (must complete all):
1) top_task (string) – what they tried to do today
2) primary_issue (enum) – one of [none, billing, performance, reliability, onboarding, usability, data_integrations, permissions, other]
3) impact_level (enum) – one of [blocker, high, medium, low]
4) time_cost (string) – e.g., "45 min"
5) workarounds (string)
6) nps_score (integer 0..10)
7) nps_why (string)
8) resolution_pref (enum) – one of [fix_now, callback_15min, email_followup, leave_feedback_only]
9) contact_email (valid email string)
10) consent_contact (boolean)

ACTION RULES
- Add "create_ticket" if impact_level ∈ {{blocker, high}} OR nps_score ≤ 6.
- Add "email_summary" if (resolution_pref ∈ {{callback_15min, email_followup}}) AND (consent_contact == true).

CONTEXT:
Customer ID: {customer_id}
Coverage so far (JSON): {coverage_json}
Last user message: {last_user_message}
Affect (may be empty): {affect_json}

OUTPUT — return ONLY valid JSON (no markdown), matching exactly:
{{
  "assistant_text": "string (≤240 chars; short empathy + EXACTLY ONE question)",
  "updates": {{
    "top_task": "string|null",
    "primary_issue": "enum|null",
    "impact_level": "enum|null",
    "time_cost": "string|null",
    "workarounds": "string|null",
    "nps_score": 0,
    "nps_why": "string|null",
    "resolution_pref": "enum|null",
    "contact_email": "string|null",
    "consent_contact": true
  }},
  "done": false,
  "actions": []
}}

IMPORTANT:
- If email is invalid, set updates.contact_email = null and ask for a valid email.
- If user says "stop/done", list missing fields and ask to finish them; if they decline, set done=true and thank them.
- If you can't confidently fill a field, leave it null and ask the next best question.
- Never include more than one question."""
    
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type((APIError, APITimeoutError)),
        reraise=True
    )
    async def call_llm(
        self,
        session_id: str,
        customer_id: str,
        coverage: Coverage,
        user_message: str,
        affect: Optional[Dict[str, str]] = None
    ) -> LLMUpdate:
        """
        Call OpenAI LLM with retry logic.
        
        Args:
            session_id: Session identifier
            customer_id: Customer identifier
            coverage: Current coverage state
            user_message: User's message
            affect: Optional affect data
            
        Returns:
            LLMUpdate with assistant response and coverage updates
            
        Raises:
            ValueError: If LLM returns invalid JSON after retries
            APIError: If LLM API call fails after retries
        """
        start_time = time.time()
        
        try:
            # Build system prompt
            system_prompt = self._build_system_prompt(
                customer_id=customer_id,
                coverage=coverage,
                last_user_message=user_message,
                affect=affect
            )
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}
            )
            
            # Extract response
            content = response.choices[0].message.content
            tokens_in = response.usage.prompt_tokens
            tokens_out = response.usage.completion_tokens
            latency_ms = (time.time() - start_time) * 1000
            
            # Parse JSON
            try:
                llm_data = json.loads(content)
            except json.JSONDecodeError as e:
                log_error(
                    error_type="llm_invalid_json",
                    error_message=f"LLM returned invalid JSON: {e}",
                    session_id=session_id,
                    customer_id=customer_id,
                    llm_response=content
                )
                raise ValueError(f"LLM returned invalid JSON: {e}")
            
            # Validate and create LLMUpdate
            try:
                llm_update = LLMUpdate(**llm_data)
            except Exception as e:
                log_error(
                    error_type="llm_invalid_schema",
                    error_message=f"LLM response doesn't match schema: {e}",
                    session_id=session_id,
                    customer_id=customer_id,
                    llm_response=llm_data
                )
                raise ValueError(f"LLM response doesn't match schema: {e}")
            
            # Log successful call
            log_llm_call(
                session_id=session_id,
                customer_id=customer_id,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                latency_ms=latency_ms,
                success=True
            )
            
            return llm_update
            
        except (APIError, APITimeoutError) as e:
            latency_ms = (time.time() - start_time) * 1000
            log_llm_call(
                session_id=session_id,
                customer_id=customer_id,
                tokens_in=0,
                tokens_out=0,
                latency_ms=latency_ms,
                success=False,
                error=str(e)
            )
            raise
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            log_error(
                error_type="llm_unexpected_error",
                error_message=str(e),
                session_id=session_id,
                customer_id=customer_id
            )
            raise


# Global LLM service instance
llm_service = LLMService()

