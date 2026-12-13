"""Step 2 tests: four critics in parallel. No API calls."""

import json
import time
from pathlib import Path

from arena.panel import PANEL, run_panel
from arena.personas import load_persona

ARTIFACT = (Path(__file__).resolve().parent.parent / "examples" / "audit_log_export.md").read_text()


def good_reply(category):
    return json.dumps(
        {
            "severity": "Minor",
            "headline": "Something small.",
            "findings": [{"category": category, "evidence_class": "Missing information", "text": "x", "quote": None}],
            "blocking_question": None,
        }
    )


class PerPersonaClient:
    """Answers each critic by recognising its name in the system prompt."""

    def __init__(self, fail_for=None, delay=0.0):
        self.fail_for, self.delay = fail_for, delay

    def complete(self, model, system, user):
        time.sleep(self.delay)
        for pid in PANEL:
            persona = load_persona(pid)
            if persona.name in system:
                if pid == self.fail_for:
                    raise ConnectionError("provider down")
                return good_reply(persona.categories[0])
        raise AssertionError("unknown persona")


def test_all_personas_load_with_five_categories_and_unique_prefixes():
    personas = [load_persona(p) for p in PANEL]
    assert all(len(p.categories) == 5 for p in personas)
    assert len({p.id_prefix for p in personas}) == 4


def test_results_come_back_in_panel_order_with_their_own_prefixes():
    results = run_panel(PerPersonaClient(), "m", ARTIFACT, "Feature specification")
    assert [r.persona_id for r in results] == list(PANEL)
    prefixes = [r.review.findings[0].id.split("-")[0] for r in results]
    assert prefixes == ["BUS", "ENG", "UX", "SEC"]


def test_one_failing_critic_does_not_stop_the_others():
    results = run_panel(PerPersonaClient(fail_for="engineer"), "m", ARTIFACT, "Feature specification")
    status = {r.persona_id: r.status for r in results}
    assert status == {"buyer": "ok", "engineer": "error", "user": "ok", "gatekeeper": "ok"}


def test_critics_run_in_parallel():
    started = time.monotonic()
    run_panel(PerPersonaClient(delay=0.3), "m", ARTIFACT, "Feature specification")
    assert time.monotonic() - started < 0.9  # sequential would take at least 1.2s


def test_progress_reports_each_critic_once_and_flags_failures():
    seen = []
    results = run_panel(PerPersonaClient(fail_for="user"), "m", ARTIFACT, "Feature specification",
                        on_progress=lambda who, state: seen.append((who, state)))
    assert [r.persona_id for r in results] == list(PANEL)  # order kept
    assert sorted(seen) == sorted([("buyer", "done"), ("engineer", "done"), ("user", "error"), ("gatekeeper", "done")])
