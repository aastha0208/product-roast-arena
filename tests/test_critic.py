"""Step 1 tests. No API calls: a fake client returns scripted replies."""

import json
from pathlib import Path

from arena.critic import run_critic
from arena.personas import load_persona

ARTIFACT = (Path(__file__).resolve().parent.parent / "examples" / "audit_log_export.md").read_text()
GATEKEEPER = load_persona("gatekeeper")


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, model, system, user):
        self.calls.append(user)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def reply(**overrides):
    body = {
        "severity": "Critical",
        "headline": "Pasted credentials and unredacted personal data.",
        "findings": [
            {
                "category": "Access control",
                "evidence_class": "Explicit issue",
                "text": "Long-lived credentials pasted into a settings page.",
                "quote": "credentials the admin pastes into the settings page",
            },
            {"category": "Data exposure", "evidence_class": "Missing information", "text": "No redaction rule.", "quote": None},
        ],
        "blocking_question": "How are exports authenticated without long-lived keys?",
    }
    body.update(overrides)
    return json.dumps(body)


def run(client):
    return run_critic(client, "test-model", GATEKEEPER, ARTIFACT, "Feature specification")


def test_valid_reply_gets_ids_and_keeps_verified_quote():
    result = run(FakeClient([reply()]))
    assert result.status == "ok" and result.retries == 0
    ids = [f.id for f in result.review.findings]
    assert ids == ["SEC-1", "SEC-2"]
    assert result.review.findings[0].evidence_class == "Explicit issue"
    assert result.review.findings[0].quote_not_found is False


def test_retry_uses_the_retried_reply():
    client = FakeClient(["not json at all", reply(headline="Second answer")])
    result = run(client)
    assert result.status == "ok" and result.retries == 1
    assert result.review.headline == "Second answer"
    assert "previous reply was rejected" in client.calls[1]


def test_two_bad_replies_become_an_error_not_a_crash():
    result = run(FakeClient(["nope", "still nope"]))
    assert result.status == "error" and "ValueError" in result.error
    assert len(result.raw_outputs) == 2


def test_api_failure_becomes_an_error_not_a_crash():
    result = run(FakeClient([TimeoutError("slow")]))
    assert result.status == "error" and "TimeoutError" in result.error


def test_unknown_category_triggers_retry():
    bad = reply(findings=[{"category": "Vibes", "evidence_class": "Potential risk", "text": "x", "quote": None}])
    result = run(FakeClient([bad, reply()]))
    assert result.retries == 1 and result.status == "ok"


def test_made_up_quote_is_downgraded():
    fake_quote = reply(findings=[{"category": "Audit trail", "evidence_class": "Explicit issue", "text": "x", "quote": "logs are deleted daily"}])
    finding = run(FakeClient([fake_quote])).review.findings[0]
    assert finding.evidence_class == "Potential risk" and finding.quote_not_found is True


def test_no_material_concern_with_findings_is_rejected():
    contradictory = reply(severity="No material concern")
    result = run(FakeClient([contradictory, reply(severity="No material concern", findings=[])]))
    assert result.retries == 1 and result.review.findings == []


def test_code_fenced_json_is_accepted():
    result = run(FakeClient(["```json\n" + reply() + "\n```"]))
    assert result.status == "ok" and result.retries == 0


def test_roast_line_is_kept_and_optional():
    with_line = run(FakeClient([reply(roast_line="  Pasted credentials? Absolutely not. ")]))
    assert with_line.review.roast_line == "Pasted credentials? Absolutely not."
    assert run(FakeClient([reply()])).review.roast_line is None
