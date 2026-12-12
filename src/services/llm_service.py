"""OpenAI feedback extraction with one application-level retry at most."""

import asyncio
import json
import time
from typing import Dict, Optional

from openai import APIConnectionError, APIResponseValidationError, APIStatusError, OpenAI, OpenAIError
from openai.types import CompletionUsage
from openai.types.chat import ChatCompletionMessageParam
from pydantic import ValidationError

from src.config import settings
from src.models.session import LLMUpdate
from src.models.responses import Coverage
from src.utils.logging import log_llm_call


_CORRECTIONS = {
    "invalid_json": "The previous response was invalid JSON. Return a single valid JSON object without markdown.",
    "invalid_schema": (
        "The previous response did not match the schema. Return assistant_text as a string, "
        "updates as an object with the specified field types, done as a boolean, and actions as an array of strings."
    ),
}


class LLMResponseError(ValueError):
    """A model response could not be decoded or validated."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__({
            "invalid_json": "The model did not return valid JSON.",
            "invalid_schema": "The model response did not match the expected schema.",
        }[reason])


class LLMServiceError(RuntimeError):
    """A provider request failed without exposing upstream details."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__({
            "provider_unavailable": "The model provider is temporarily unavailable.",
            "provider_error": "The model provider rejected the request.",
        }[reason])


def _is_transient(error: OpenAIError) -> bool:
    if isinstance(error, APIConnectionError):
        return True
    if not isinstance(error, APIStatusError) or error.response.headers.get("x-should-retry") == "false":
        return False
    if error.status_code == 429 and error.code == "insufficient_quota":
        return False
    return error.status_code in {408, 409, 429} or 500 <= error.status_code < 600


class LLMService:
    """Service for interacting with OpenAI LLM."""
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, *, client=None):
        """
        Initialize LLM service.
        
        Args:
            api_key: OpenAI API key (defaults to settings.openai_api_key)
            model: Model name (defaults to settings.model)
            client: Optional synchronous client, including an offline test adapter
        """
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.model
        self.temperature = settings.temperature
        self.max_tokens = settings.max_tokens
        self.timeout = settings.llm_timeout
        self.max_retries = min(settings.llm_max_retries, 1)
        self.retry_delay = 1.0
        if client is None:
            client = OpenAI(api_key=self.api_key, timeout=self.timeout, max_retries=0)
        elif isinstance(client, OpenAI):
            client = client.with_options(timeout=self.timeout, max_retries=0)
        self.client = client
    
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
- Suggest "email_summary" only if resolution_pref ∈ {{callback_15min, email_followup}}, consent_contact == true, and contact_email is valid.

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
    
    def _request_update(
        self, messages: list[ChatCompletionMessageParam]
    ) -> tuple[LLMUpdate | LLMResponseError | LLMServiceError, CompletionUsage | None]:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"},
            )
        except json.JSONDecodeError:
            return LLMResponseError("invalid_json"), None
        except APIResponseValidationError:
            return LLMResponseError("invalid_schema"), None
        except OpenAIError as error:
            reason = "provider_unavailable" if _is_transient(error) else "provider_error"
            return LLMServiceError(reason), None

        choices = getattr(response, "choices", None)
        message = getattr(choices[0], "message", None) if isinstance(choices, list) and choices else None
        content = getattr(message, "content", None)
        usage = getattr(response, "usage", None)

        if not isinstance(content, str) or not content.strip():
            return LLMResponseError("invalid_json"), usage
        try:
            data = json.loads(content)
        except (ValueError, RecursionError):
            return LLMResponseError("invalid_json"), usage
        try:
            return LLMUpdate.model_validate(data), usage
        except ValidationError:
            return LLMResponseError("invalid_schema"), usage

    async def call_llm(
        self,
        session_id: str,
        customer_id: str,
        coverage: Coverage,
        user_message: str,
        affect: Optional[Dict[str, str]] = None
    ) -> LLMUpdate:
        """Return validated coverage or raise a sanitized response or provider error.

        The synchronous SDK runs in a worker thread. Cancellation of the caller
        does not interrupt an in-flight SDK call, which has its own timeout.
        """
        system_prompt = self._build_system_prompt(customer_id, coverage, user_message, affect)
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        attempt = 1
        while True:
            started = time.perf_counter()
            result, usage = await asyncio.to_thread(self._request_update, messages)
            failed = isinstance(result, (LLMResponseError, LLMServiceError))
            log_llm_call(
                session_id=session_id,
                customer_id=customer_id,
                tokens_in=getattr(usage, "prompt_tokens", 0) or 0,
                tokens_out=getattr(usage, "completion_tokens", 0) or 0,
                latency_ms=(time.perf_counter() - started) * 1000,
                success=not failed,
                attempt=attempt,
                **({"error": result.reason} if failed else {}),
            )
            if not failed:
                return result
            if attempt > self.max_retries or result.reason == "provider_error":
                raise result

            attempt += 1
            if isinstance(result, LLMResponseError):
                messages = [*messages, {"role": "system", "content": _CORRECTIONS[result.reason]}]
            else:
                await asyncio.sleep(self.retry_delay)


# Global LLM service instance
llm_service = LLMService()

