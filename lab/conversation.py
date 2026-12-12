"""Record an offline multi-turn POST /turn transcript for the public lab."""
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

if __name__ == "__main__":
    import os
    os.environ.update(OPENAI_API_KEY="fixture-only", TURN_API_KEY="fixture-only")

from lab.store import Store
from fastapi.testclient import TestClient
from src.config import settings
from src.main import app
from src.models.responses import Coverage
from src.models.session import LLMUpdate
from src.services.turn_service import turn_service

OUTPUT = Path(__file__).resolve().parents[1] / "docs/lab/conversation.json"
REQUESTS = [
    ("A", "I was charged twice. Please email me at lee@example.org."),
    ("B", "Can you send me the details of this bill?"),
    ("A", "Please stop contacting me."),
    ("A", "I still see both charges on the statement."),
]


def record():
    store, transcript = Store(), []
    proposal = Coverage(impact_level="high", resolution_pref="email_followup",
                        consent_contact=True, contact_email="lee@example.org")
    provider = AsyncMock()
    provider.call_llm.return_value = LLMUpdate(assistant_text="Thanks for reporting this.", updates=proposal)
    client = TestClient(app)
    with patch.object(turn_service.session_service, "_client", store), patch.object(turn_service, "llm_service", provider):
        for customer, text in REQUESTS:
            request = dict(session_id="billing-42", customer_id=customer, user_message=text)
            before, attempts = dict(store), provider.call_llm.await_count
            response = client.post("/turn", json=request, headers={"X-Api-Key": settings.turn_api_key})
            data = response.json()
            calls = provider.call_llm.await_count - attempts
            transcript.append(dict(
                request=request, status=response.status_code, provider_calls=calls,
                proposed_consent=proposal.consent_contact if calls else None,
                verified_consent=data.get("coverage", {}).get("consent_contact"),
                actions=data.get("actions", []), saved=before != store, detail=data.get("detail"),
            ))
    return transcript


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(record(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
