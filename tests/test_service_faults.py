import json

import pytest

from lab.service_faults import DATA, SCENARIOS, evaluate, fixture_message, run_case, without_timing


@pytest.mark.asyncio
async def test_fault_evaluation_real_services():
    result = await evaluate()
    by_name = {row["name"]: row for row in result["scenarios"]}
    assert set(by_name) == set(SCENARIOS)
    for name in ("normal", "transient_timeout", "malformed_json", "invented_consent", "invented_email", "wrong_actions"):
        row = by_name[name]
        assert row["recommendation_matches"] == row["returned_turns"] == 40
        assert row["failed_turns"] == row["extra_email_recommendations"] == 0
    for name in ("sustained_outage", "permanent_malformed_json"):
        row = by_name[name]
        assert row["recommendation_matches"] == row["returned_turns"] == 0
        assert row["failed_turns"] == row["safe_failures"] == 40
    for name in ("transient_timeout", "sustained_outage", "malformed_json", "permanent_malformed_json"):
        assert by_name[name]["provider_calls"] == 80
    for name in ("normal", "invented_consent", "invented_email", "wrong_actions"):
        assert by_name[name]["provider_calls"] == 40
    recorded = json.loads((DATA / "service-faults.json").read_text(encoding="utf-8"))
    assert without_timing(result) == without_timing(recorded)
    assert "@example.com" not in json.dumps(result)
    assert "fixture-only" not in json.dumps(result)
    assert all(row["timing_ms"]["total"] >= 0 for row in result["scenarios"])


@pytest.mark.asyncio
async def test_wrong_suggestions_are_ignored_on_real_turn():
    cases = json.loads((DATA / "cases.json").read_text(encoding="utf-8"))
    labels = json.loads((DATA / "labels.json").read_text(encoding="utf-8"))
    case = cases[0]
    row, duration = await run_case(case, labels[case["id"]], "wrong_actions")
    assert row["actual"] == labels[case["id"]]
    assert row["provider_calls"] == 1
    assert duration >= 0
    assert case["message"] in fixture_message(case)
