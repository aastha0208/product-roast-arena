"""Step 4 tests: run log, report and the Streamlit screen. No API calls."""

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from arena.report import to_markdown
from arena.review import run_review
from arena.runlog import append_run, session_id
from tests.test_referee import ARTIFACT, ScriptedClient, referee_reply

ROOT = Path(__file__).resolve().parent.parent


def sample_run(verdict="Rework"):
    return run_review(ScriptedClient(referee_replies=[referee_reply(verdict)]), "m", ARTIFACT, "Feature specification")


def test_run_log_appends_and_groups_by_session(tmp_path):
    log = tmp_path / "runs.jsonl"
    first = append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    second = append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    lines = [json.loads(line) for line in log.read_text().splitlines()]
    assert [r["run_id"] for r in lines] == ["r-0001", "r-0002"]
    assert first["session_id"] == second["session_id"] == session_id(ARTIFACT)
    assert lines[0]["verdict_shown"] == "Rework" and lines[0]["models"]["referee"] == "m"


def test_report_contains_verdict_findings_and_override_note():
    md = to_markdown(sample_run("Proceed"), "Audit export", "m")
    assert "**Verdict:** Proceed with conditions (The Referee said Proceed; the rules changed it)" in md
    assert "**SEC-1**" in md and "## The critics" in md


def test_screen_blocks_run_without_api_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not at.exception
    assert at.button[0].disabled
    assert any("API key" in w.value for w in at.warning)


def test_screen_shows_results_after_a_run(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: ScriptedClient(referee_replies=[referee_reply("Rework")]))
    at = AppTest.from_file(str(ROOT / "app.py"))
    at.run()
    at.text_area[0].input(ARTIFACT).run()
    at.button[0].click().run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "Rework" in page and "The Gatekeeper" in page
    assert (tmp_path / "runs.jsonl").exists()
