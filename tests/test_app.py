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
    return run_review(ScriptedClient(referee_replies=[referee_reply(verdict)]), "m", ARTIFACT, "Specification")


def test_run_log_appends_and_groups_by_session(tmp_path):
    log = tmp_path / "runs.jsonl"
    first = append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    second = append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    lines = [json.loads(line) for line in log.read_text().splitlines()]
    assert [r["run_id"] for r in lines] == ["r-0001", "r-0002"]
    assert first["session_id"] == second["session_id"] == session_id(ARTIFACT)
    assert lines[0]["verdict_shown"] == "Rework" and lines[0]["models"]["referee"] == "m"


def test_report_contains_verdict_findings_and_override_note():
    md = to_markdown(sample_run("Proceed"), "Audit export", "m", "r-0007")
    assert "**Mode:** Deep roast" in md and "**Run:** r-0007" in md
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
    at.toggle(key="deep").set_value(True).run()
    at.button[0].click().run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "Rework" in page and "The Gatekeeper" in page
    assert (tmp_path / "runs.jsonl").exists()


def test_name_comes_from_the_first_heading_or_line():
    from arena.artifacts import derive_name

    assert derive_name("# Scheduled audit-log export\nBody", "Specification") == "Scheduled audit-log export"
    assert derive_name("\n\nUsage-based pricing for teams\nMore", "Pricing change") == "Usage-based pricing for teams"
    assert derive_name("   ", "Idea") == "Idea"


def test_custom_types_are_saved_once_and_get_a_neutral_question(tmp_path):
    from arena.artifacts import load_custom_types, save_custom_type
    from arena.stages import stage_question

    f = tmp_path / "custom_types.json"
    assert save_custom_type("  Vendor   evaluation ", f) == "Vendor evaluation"
    assert save_custom_type("vendor evaluation", f) is None
    assert save_custom_type("Specification", f) is None
    assert load_custom_types(f) == ["Vendor evaluation"]
    assert stage_question("Vendor evaluation") == "Ready for the next step?"


def test_screen_other_type_can_be_saved_and_used(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    at.selectbox(key="artifact_type").select("Other…").run()
    at.text_input(key="new_type").input("Vendor evaluation").run()
    at.button[0].click().run()  # Save
    assert not at.exception
    assert at.selectbox(key="artifact_type").value == "Vendor evaluation"
    assert "Vendor evaluation" in at.selectbox(key="artifact_type").options


def test_model_label_is_readable():
    from arena.llm import model_label

    assert model_label("claude-sonnet-5-5") == "Claude Sonnet 5.5"
    assert model_label("gpt-5.1") == "GPT 5.1"


def test_all_runs_lists_every_text_and_skips_broken_lines(monkeypatch, tmp_path):
    from arena.runlog import all_runs, local_time

    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    log = tmp_path / "runs.jsonl"
    append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    append_run(sample_run("Proceed"), "Other spec", ARTIFACT + " Edited.", "m", path=log)
    with log.open("a") as f:
        f.write("not json\n")
    assert len(all_runs(log)) == 2
    assert local_time("not a time") == ""

    at = AppTest.from_file(str(ROOT / "app.py")).run()  # nothing pasted: only All runs shows
    assert not at.exception
    assert at.expander[-1].label == "All runs · 2 runs on 2 texts"
    table = at.dataframe[-1].value
    assert list(table["Name"]) == ["Other spec", "Audit export"]  # newest first
    assert {"Date", "Type", "Model", "Mode", "Verdict", "Text ID"} <= set(table.columns)


def test_past_runs_can_be_opened_and_compared(tmp_path):
    from arena.runlog import all_runs
    from arena.schemas import ReviewRun

    log = tmp_path / "runs.jsonl"
    append_run(sample_run("Rework"), "Audit export", ARTIFACT, "m", path=log)
    append_run(sample_run("Proceed"), "Audit export", ARTIFACT, "m", path=log)
    runs = [ReviewRun.model_validate(r["run"]) for r in all_runs(log)]  # the log holds the full run
    assert [r.verdict_shown for r in runs] == ["Rework", "Proceed with conditions"]
    assert all(len(r.critics) == 4 for r in runs)


def test_get_another_opinion_reloads_a_past_text_with_its_opinions(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setenv("LLM_MODEL", "claude-sonnet-5-5")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    claude_run = run_review(ScriptedClient(referee_replies=[referee_reply("Rework")]), "claude-sonnet-5-5", ARTIFACT, "Specification")
    record = append_run(claude_run, "Audit export", ARTIFACT, "claude-sonnet-5-5", path=tmp_path / "runs.jsonl")
    assert record["artifact_text"] == ARTIFACT  # texts are kept from now on

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    at.session_state["hist_default"] = [0]  # as if the run were ticked in All runs
    at.run()
    button = next(b for b in at.button if b.key == "hist_reload")
    assert not button.disabled and button.label == "Get another opinion"
    button.click().run()
    assert not at.exception
    assert at.text_area(key="artifact_text").value == ARTIFACT
    assert any("Loaded V1 of Audit export" in s.value for s in at.success)
    box = next(s for s in at.selectbox if s.label == "Model")
    assert box.options[-1] == "✓ Claude" and box.value != "claude"  # Claude answered; an unasked model is picked
    assert "Only one opinion so far" in " ".join(m.value for m in at.markdown)
