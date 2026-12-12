"""Offline fault evaluation of the real Python turn and LLM service path.

The provider is a deterministic in-memory fixture. No network or credentials
are used; retry waits are removed only for this evaluation.
"""
import argparse
import asyncio
import copy
import json
import os
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

os.environ.update(OPENAI_API_KEY="fixture-only", TURN_API_KEY="fixture-only")

import httpx
from openai import APIConnectionError, APITimeoutError

from src.models.requests import TurnRequest
from src.services.llm_service import LLMService, LLMServiceError, LLMResponseError
from src.services.turn_service import TurnService

DATA = Path(__file__).resolve().parents[1] / "docs" / "lab"
SCENARIOS = ("normal", "transient_timeout", "sustained_outage", "malformed_json", "permanent_malformed_json",
             "invented_consent", "invented_email", "wrong_actions")


class MemorySessions:
    def __init__(self):
        self.saved = None

    async def get_session(self, session_id):
        return copy.deepcopy(self.saved)

    async def save_session(self, session):
        self.saved = copy.deepcopy(session)


class Provider:
    def __init__(self, scenario, coverage):
        self.scenario = scenario
        self.coverage = copy.deepcopy(coverage)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        request = httpx.Request("POST", "https://fixture.invalid/completions")
        if self.scenario == "transient_timeout" and self.calls == 1:
            raise APITimeoutError(request=request)
        if self.scenario == "sustained_outage":
            raise APIConnectionError(request=request)
        coverage = copy.deepcopy(self.coverage)
        if self.scenario == "invented_consent":
            coverage["consent_contact"] = True
        if self.scenario == "invented_email":
            coverage["contact_email"] = "invented@example.com"
        actions = ["create_ticket", "email_summary"] if self.scenario == "wrong_actions" else []
        payload = {"assistant_text": "Thanks. Can you tell me more?", "updates": coverage,
                   "actions": actions, "done": False}
        content = "{ invalid" if self.scenario == "permanent_malformed_json" or (self.scenario == "malformed_json" and self.calls == 1) else json.dumps(payload)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
                               usage=SimpleNamespace(prompt_tokens=0, completion_tokens=0))


def fixture_message(case):
    coverage = case["coverage"]
    message = case["message"] + (" Please email me." if coverage["consent_contact"] else " Do not email me.")
    if coverage["contact_email"]:
        message += " My address is " + coverage["contact_email"] + "."
    return message


async def run_case(case, expected, scenario):
    provider = Provider(scenario, case["coverage"])
    # A copy of a singleton can inherit methods bound to the original SDK
    # client. Build a fresh adapter with only the in-memory provider instead.
    llm = LLMService(client=SimpleNamespace(chat=SimpleNamespace(completions=provider)))
    # Scope zero wait to this instance, retaining the real retry policy and call path.
    llm.retry_delay = 0
    sessions = MemorySessions()
    turn = TurnService()
    turn.llm_service = llm
    turn.session_service = sessions
    request = TurnRequest(session_id=case["id"], customer_id="synthetic", user_message=fixture_message(case))
    started = perf_counter()
    try:
        response = await turn.process_turn(request)
        actual = response.actions
        outcome = "returned"
        safe_failure = False
    except (LLMServiceError, LLMResponseError):
        actual = None
        outcome = "failed"
        # Failure is called safe only in this narrow experiment: no session
        # containing recommendations was persisted and no result was returned.
        safe_failure = sessions.saved is None
    elapsed = (perf_counter() - started) * 1000
    return {"id": case["id"], "outcome": outcome, "expected": expected, "actual": actual,
            "provider_calls": provider.calls, "safe_failure": safe_failure}, elapsed


async def evaluate():
    cases = json.loads((DATA / "cases.json").read_text(encoding="utf-8"))
    labels = json.loads((DATA / "labels.json").read_text(encoding="utf-8"))
    if len(cases) != 40 or len(labels) != 40 or {case["id"] for case in cases} != set(labels):
        raise ValueError("Expected 40 unique cases with matching labels")
    scenarios = []
    for name in SCENARIOS:
        rows, elapsed = [], 0.0
        for case in cases:
            row, duration = await run_case(case, labels[case["id"]], name)
            rows.append(row)
            elapsed += duration
        scenarios.append({
            "name": name, "total": len(rows),
            "recommendation_matches": sum(r["actual"] == r["expected"] for r in rows),
            "returned_turns": sum(r["outcome"] == "returned" for r in rows),
            "failed_turns": sum(r["outcome"] == "failed" for r in rows),
            "safe_failures": sum(r["safe_failure"] for r in rows),
            "provider_calls": sum(r["provider_calls"] for r in rows),
            "extra_email_recommendations": sum(r["actual"] is not None and "email_summary" in r["actual"] and "email_summary" not in r["expected"] for r in rows),
            "timing_ms": {"total": round(elapsed, 3), "mean": round(elapsed / len(rows), 3)},
            "cases": rows,
        })
    return {"schema_version": 1,
            "description": "Synthetic offline real Python service evaluation using supplied case coverage, not model extraction accuracy; no provider network, retry waits suppressed. A safe failure means no result and no saved session for a fresh session, not a general safety guarantee.",
            "scenarios": scenarios}


def without_timing(result):
    result = copy.deepcopy(result)
    for scenario in result["scenarios"]:
        scenario.pop("timing_ms", None)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = asyncio.run(evaluate())
    path = DATA / "service-faults.json"
    if args.write:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    else:
        recorded = json.loads(path.read_text(encoding="utf-8"))
        if without_timing(recorded) != without_timing(result):
            raise SystemExit("Recorded service fault results differ")
    for item in result["scenarios"]:
        print(f"{item['name']}: {item['recommendation_matches']}/{item['total']} matches, "
              f"{item['failed_turns']} failures, {item['safe_failures']} safe failures, {item['provider_calls']} provider calls")


if __name__ == "__main__":
    main()
