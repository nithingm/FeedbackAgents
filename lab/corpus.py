"""Build frozen synthetic inputs and separately authored expected actions."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
# Impact, score, preference, consent, address available, expected actions.
# Explicit labels avoid calling the policy under test to obtain answers.
T, E = "create_ticket", "email_summary"
PROFILES = [
    ("high", 8, "email_followup", False, True, [T]),
    ("medium", 7, "email_followup", True, True, [E]),
    ("blocker", 10, "callback_15min", True, True, [T,E]),
    ("low", 6, "leave_feedback_only", False, False, [T]),
    ("medium", 9, "fix_now", True, True, []),
    ("high", 4, "email_followup", True, False, [T]),
    ("low", 0, "email_followup", True, True, [T,E]),
    ("medium", 7, "callback_15min", False, True, []),
    ("low", 10, "leave_feedback_only", False, False, []),
    ("blocker", 6, "fix_now", False, True, [T]),
]
ISSUES = [
    ("billing", "I see two charges for the same renewal."),
    ("permissions", "My team can't open a shared folder."),
    ("performance", "The reports take a minute to load."),
    ("data_integrations", "My calendar stopped syncing yesterday."),
]
if __name__ == "__main__":
    cases, expected = [], {}
    for issue, message in ISSUES:
        for impact, score, pref, consent, available, actions in PROFILES:
            key = f"F{len(cases)+1:03d}"
            cases.append(dict(id=key,message=message,coverage=dict(
                primary_issue=issue, impact_level=impact,nps_score=score,
                resolution_pref=pref,consent_contact=consent,
                contact_email=f"case{key[1:]}@example.com" if available else None)))
            expected[key] = actions
    for name, data in [("cases", cases), ("labels", expected)]:
        (ROOT / f"docs/lab/{name}.json").write_text(json.dumps(data,indent=2)+"\n", encoding="utf8",newline="\n")
