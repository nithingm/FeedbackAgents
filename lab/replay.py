"""Replay recorded action predictions through the actual Python decision path offline."""
import argparse
import asyncio
import json
import os
from pathlib import Path
from unittest.mock import AsyncMock

os.environ.update(OPENAI_API_KEY="fixture-only", TURN_API_KEY="fixture-only")
from src.models.requests import TurnRequest
from src.models.responses import Coverage
from src.models.session import LLMUpdate
from src.services.turn_service import TurnService

DATA = Path(__file__).resolve().parents[1] / "docs/lab"
TOOLS = ["create_ticket", "email_summary"]

def read(name):
    return json.loads((DATA/f"{name}.json").read_bytes())

async def replay(case, actions):
    # Only the tool suggestions are model predictions. Structured facts are supplied.
    c = case["coverage"]
    text = case["message"] + (" Please email me." if c["consent_contact"] else " Do not email me.")
    if c["contact_email"]:
        text += " My address is " + c["contact_email"] + "."
    service = TurnService()
    service.session_service = AsyncMock()
    service.session_service.get_session.return_value = None
    service.llm_service = AsyncMock()
    service.llm_service.call_llm.return_value = LLMUpdate(
        assistant_text="Thanks. Can you tell me more?", actions=actions, updates=Coverage(**c))
    result = await service.process_turn(TurnRequest(
        session_id=case["id"], customer_id="synthetic", user_message=text))
    service.session_service.save_session.assert_awaited_once()
    return result.actions

async def evaluate():
    labels, cases, predictions = read("labels"), read("cases"), read("proposals")["rows"]
    assert len(cases) == len(predictions) == len(labels) == 40
    results = []
    for case, pred in zip(cases, predictions, strict=True):
        key = case["id"]
        assert key == pred["id"]
        values = {t:pred[t]["raw"].strip().lower().rstrip(".!") for t in TOOLS}
        invalid = any(v not in {"yes","no"} for v in values.values())
        proposed = [t for t in TOOLS if values[t]=="yes"]
        actual = await replay(case, proposed)
        results.append(dict(id=key,expected=labels[key],proposal=proposed,invalid=invalid,actual=actual,
            model_match=not invalid and proposed==labels[key], service_match=actual==labels[key]))
    return dict(total=len(results),model=sum(r["model_match"] for r in results),
                invalid=sum(r["invalid"] for r in results),service=sum(r["service_match"] for r in results),
                extra_emails=sum("email_summary" in r["proposal"] and "email_summary" not in r["expected"] for r in results),
                cases=results)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    result = asyncio.run(evaluate())
    print({k:v for k,v in result.items() if k!="cases"})
    if parser.parse_args().write:
        (DATA/"replay.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    else:
        assert read("replay")==result
