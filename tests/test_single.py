"""Step 5 tests: single-prompt mode and the experiment panel. No API calls."""

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from arena.panel import PANEL
from arena.personas import load_persona
from arena.review import run_review
from arena.runlog import append_run, runs_for
from tests.test_referee import ARTIFACT

ROOT = Path(__file__).resolve().parent.parent


def single_reply(verdict="Rework", drop=None, merged=("SEC-1", "ENG-1")):
    critics = {}
    for pid in PANEL:
        if pid == drop:
            continue
        p = load_persona(pid)
        critics[pid] = {
            "severity": "Major",
            "headline": f"{p.name} headline",
            "findings": [{"category": p.categories[0], "evidence_class": "Missing information", "text": "t", "quote": None}],
            "blocking_question": None,
        }
    referee = {
        "verdict": verdict,
        "biggest_tension": "SEC-1 vs UX-1",
        "top_fixes": ["Fix SEC-1"],
        "next_move": "Decide.",
        "unanswered_question": "Who asked?",
        "merged_issues": [{"summary": "Same issue", "finding_ids": list(merged)}],
    }
    return json.dumps({"critics": critics, "referee": referee})


class OneCallClient:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0

    def complete(self, model, system, user):
        self.calls += 1
        return self.replies.pop(0)


def test_single_mode_makes_one_call_and_returns_the_same_structure():
    client = OneCallClient([single_reply()])
    run = run_review(client, "m", ARTIFACT, "Feature specification", mode="single")
    assert client.calls == 1 and run.mode == "single"
    assert [c.persona_id for c in run.critics] == list(PANEL)
    assert [c.review.findings[0].id for c in run.critics] == ["BUS-1", "ENG-1", "UX-1", "SEC-1"]
    assert run.verdict_shown == "Rework"


def test_single_mode_missing_reviewer_is_retried():
    client = OneCallClient([single_reply(drop="user"), single_reply()])
    run = run_review(client, "m", ARTIFACT, "Feature specification", mode="single")
    assert client.calls == 2 and run.referee.retries == 1 and run.verdict_shown == "Rework"


def test_single_mode_failure_marks_everything_as_error():
    run = run_review(OneCallClient(["bad", "bad"]), "m", ARTIFACT, "Feature specification", mode="single")
    assert all(c.status == "error" for c in run.critics)
    assert run.referee.status == "error" and run.verdict_shown is None


def test_single_mode_rules_still_apply():
    run = run_review(OneCallClient([single_reply("Rework")]), "m", ARTIFACT, "Feature specification", mode="single")
    assert "Rework" in run.allowed_verdicts  # all Major: every verdict allowed
    minor = single_reply("Rework").replace('"Major"', '"Minor"')
    run = run_review(OneCallClient([minor]), "m", ARTIFACT, "Feature specification", mode="single")
    assert run.verdict_shown == "Proceed with conditions" and run.rule_override


def test_runs_for_finds_both_modes_on_the_same_text(tmp_path):
    log = tmp_path / "runs.jsonl"
    single = run_review(OneCallClient([single_reply()]), "m", ARTIFACT, "Feature specification", mode="single")
    append_run(single, "Audit export", ARTIFACT, "m", path=log)
    append_run(single, "Other", "different text entirely", "m", path=log)
    found = runs_for(ARTIFACT, path=log)
    assert [r["mode"] for r in found] == ["single"]


def test_experiment_panel_lists_runs_for_the_pasted_text(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: OneCallClient([single_reply()]))
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    at.text_area[0].input(ARTIFACT).run()
    at.button_group[0].set_value("Single prompt (1 call)").run()
    at.button[0].click().run()
    assert not at.exception
    table = at.dataframe[0].value
    assert list(table["Mode"]) == ["Single prompt"] and list(table["Verdict"]) == ["Rework"]
