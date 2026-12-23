"""Step 4 tests: run log, report and the Streamlit screen. No API calls."""

import json
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from arena.report import to_markdown
from arena.review import run_review
from arena.runlog import append_run, session_id
from arena.schemas import VERDICT_MEANING, Context
from arena.ui_style import CSS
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
    assert VERDICT_MEANING["Rework"] in page  # the banner says what the verdict means
    assert (tmp_path / "runs.jsonl").exists()
    assert at.checkbox(key="pick_r-0001").value  # the new run is ticked, so it shows at the top
    assert "the text in the box" in page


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

    at = AppTest.from_file(str(ROOT / "app.py")).run()  # nothing pasted: the side panel lists every run
    assert not at.exception
    side = " ".join(m.value for m in at.sidebar.markdown)
    specs = [b.label for b in at.sidebar.button if str(b.key).startswith("fold_")]  # each card's heading folds it
    assert "2 runs · 2 texts" in side
    assert len(specs) == 2 and "Other spec" in specs[0] and "Audit export" in specs[1]  # the newest spec first
    boxes = at.sidebar.checkbox
    assert [b.key for b in boxes] == ["pick_r-0002", "pick_r-0001"]
    assert "Deep" in boxes[0].label and "4 findings" not in boxes[0].label
    assert "r-0002" in side and "Text ID" in side  # run id, findings, time and Text ID stay visible


def test_ticking_a_run_shows_it_and_greys_other_specs(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    log = tmp_path / "runs.jsonl"
    append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    append_run(sample_run("Proceed"), "Other spec", ARTIFACT + " Edited.", "m", path=log)

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert "runs_scope" not in at.session_state  # no Current / All Roasts switch: every roast is listed
    at.checkbox(key="pick_r-0001").check().run()
    assert not at.exception
    assert at.checkbox(key="pick_r-0002").disabled  # another spec can't be ticked alongside
    page = " ".join(m.value for m in at.markdown)
    assert "1 run · V1 of Audit export" in page and "The Gatekeeper" in page
    assert next(b for b in at.button if b.key == "load_text").label == "Load this text"
    clears = [b for b in at.sidebar.button if str(b.key).startswith("clear_")]
    assert len(clears) == 1  # only the card with ticks offers Clear
    clears[0].click().run()
    assert not [b for b in at.sidebar.button if str(b.key).startswith("clear_")]
    assert not at.checkbox(key="pick_r-0001").value and not at.checkbox(key="pick_r-0002").disabled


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
    at.session_state["pick_r-0001"] = True  # as if the run were ticked in Your runs
    at.run()
    button = next(b for b in at.button if b.key == "load_text")
    assert not button.disabled and button.label == "Load this text"
    button.click().run()
    assert not at.exception
    assert at.text_area(key="artifact_text").value == ARTIFACT
    assert any("Loaded V1 of Audit export" in s.value for s in at.success)
    box = next(s for s in at.selectbox if s.label == "Model")
    assert box.options[-1] == "✓ Claude" and box.value != "claude"  # Claude answered; an unasked model is picked
    assert "Only one opinion so far" in " ".join(m.value for m in at.markdown)
    assert at.checkbox(key="pick_r-0001").value  # the loaded opinion stays ticked
    assert not any(b.key == "load_text" for b in at.button)  # it is the text in the box now


def test_reviewing_a_run_hides_the_input_and_new_roast_gives_an_empty_box(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: ScriptedClient(referee_replies=[referee_reply("Rework")]))
    at = AppTest.from_file(str(ROOT / "app.py"))
    at.run()
    at.text_area[0].input(ARTIFACT).run()
    at.toggle(key="deep").set_value(True).run()
    at.button[0].click().run()  # roast: stays in the new-roast view, with the results below
    assert at.text_area(key="artifact_text").value == ARTIFACT and at.checkbox(key="pick_r-0001").value

    at.checkbox(key="pick_r-0001").uncheck().run()  # touching Your runs opens the review view
    at.checkbox(key="pick_r-0001").check().run()
    assert not at.exception
    assert len(at.text_area) == 0  # no input while reviewing
    page = " ".join(m.value for m in at.main.markdown)
    assert "pra-results-head" in page and "The Gatekeeper" in page
    assert any(b.key == "back_to_roast" for b in at.button)

    at.button(key="back_to_roast").click().run()  # back to the input, with the text and its opinion
    assert not at.exception
    assert at.text_area[0].value == ARTIFACT
    assert at.checkbox(key="pick_r-0001").value

    at.button(key="start_fresh").click().run()  # an empty box for something new; the run stays in All Roasts
    assert at.text_area[0].value == ""
    assert not at.checkbox(key="pick_r-0001").value

    at.checkbox(key="pick_r-0001").check().run()  # review again, then New Roast: an empty box
    at.button(key="new_roast").click().run()
    assert not at.exception
    assert at.text_area[0].value == "" and not at.checkbox(key="pick_r-0001").value

    at.text_area[0].input("A draft I have not roasted yet.").run()  # an unroasted draft survives New Roast
    at.checkbox(key="pick_r-0001").check().run()
    at.button(key="new_roast").click().run()
    assert at.text_area[0].value == "A draft I have not roasted yet."


def test_new_roast_is_greyed_out_until_a_roast_is_finished(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: ScriptedClient(referee_replies=[referee_reply("Rework")]))
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    assert at.button(key="new_roast").disabled  # an empty box
    at.text_area[0].input(ARTIFACT).run()
    assert at.button(key="new_roast").disabled  # a draft that was never roasted
    at.toggle(key="deep").set_value(True).run()
    at.button[0].click().run()
    assert not at.exception
    assert not at.button(key="new_roast").disabled  # a finished roast to move on from

    at.text_area[0].input(ARTIFACT + " Edited.").run()
    assert not at.button(key="new_roast").disabled  # the old results still show
    at.button(key="start_fresh").click().run()
    assert at.button(key="new_roast").disabled
    at.checkbox(key="pick_r-0001").check().run()
    assert not at.button(key="new_roast").disabled  # reviewing: the way back to a new roast
    at.button(key="new_roast").click().run()
    assert at.button(key="new_roast").disabled


def test_try_a_sample_fills_an_empty_box(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    at.selectbox(key="artifact_type").select("Idea").run()
    at.button(key="try_sample").click().run()
    assert not at.exception
    assert at.text_area[0].value == ARTIFACT and at.selectbox(key="artifact_type").value == "Specification"
    assert not at.button[0].disabled and not (tmp_path / "runs.jsonl").exists()  # ready to roast; nothing ran
    assert not any(b.key == "try_sample" for b in at.button)  # never over text you already have
    at.button(key="start_fresh").click().run()
    assert at.button(key="try_sample")


def test_the_greyed_out_note_needs_another_spec(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    log = tmp_path / "runs.jsonl"
    for name, text, expected in (("Audit export", ARTIFACT, False), ("Another spec", ARTIFACT + " Other.", True)):
        append_run(sample_run(), name, text, "m", path=log)
        at = AppTest.from_file(str(ROOT / "app.py")).run()
        at.checkbox(key="pick_r-0001").check().run()
        assert not at.exception
        assert any("Others are greyed out" in c.value for c in at.sidebar.caption) is expected


def test_the_progress_card_and_the_fixes_landed_note_have_their_own_styles():
    for name in ("pra-progress", "pra-landed"):  # a second rule for a name would restyle the first box
        assert len(re.findall(rf"^\.{name} \{{", CSS, re.M)) == 1, name


def test_a_model_label_left_in_the_pick_does_not_break_either_view(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    for view in ("review", "new"):
        at = AppTest.from_file(str(ROOT / "app.py"))
        at.session_state["picked"] = "✓ Claude"  # the dropdown's label, not the model id
        at.session_state["view"] = view
        at.run()
        assert not at.exception, view
        assert at.session_state["picked"] == "claude"  # mapped back to the model


def test_folding_a_spec_card_hides_its_runs_and_keeps_its_ticks(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    append_run(sample_run(), "Audit export", ARTIFACT, "m", path=tmp_path / "runs.jsonl")
    at = AppTest.from_file(str(ROOT / "app.py")).run()
    at.checkbox(key="pick_r-0001").check().run()
    fold = next(b for b in at.sidebar.button if str(b.key).startswith("fold_"))
    fold.click().run()  # fold: the run's checkbox goes, its tick stays
    assert not at.exception
    assert not [c for c in at.sidebar.checkbox if c.key == "pick_r-0001"]
    assert at.session_state["pick_r-0001"]
    assert "1 ticked" in next(b for b in at.sidebar.button if str(b.key).startswith("fold_")).label
    next(b for b in at.sidebar.button if str(b.key).startswith("fold_")).click().run()  # open again
    assert at.checkbox(key="pick_r-0001").value


def test_expand_and_collapse_all_and_clear_on_a_folded_card(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    log = tmp_path / "runs.jsonl"
    append_run(sample_run(), "Audit export", ARTIFACT, "m", path=log)
    append_run(sample_run(), "Audit export", ARTIFACT + " Edited.", "m2", path=log)  # V2, another model
    append_run(sample_run(), "Other spec", ARTIFACT + " Other.", "m", path=log)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert at.button(key="expand_all").disabled and not at.button(key="collapse_all").disabled  # cards start open
    at.checkbox(key="pick_r-0001").check().run()
    at.checkbox(key="pick_r-0002").check().run()

    at.button(key="collapse_all").click().run()
    assert not at.exception
    assert not at.sidebar.checkbox and at.button(key="collapse_all").disabled
    assert any("2 ticked" in b.label for b in at.sidebar.button)  # ticks survive

    next(b for b in at.sidebar.button if str(b.key).startswith("fold_")).click().run()  # one open, one folded
    assert not at.button(key="expand_all").disabled and not at.button(key="collapse_all").disabled
    at.button(key="collapse_all").click().run()

    next(b for b in at.sidebar.button if str(b.key).startswith("clear_")).click().run()  # clears while folded
    at.button(key="expand_all").click().run()
    assert len(at.sidebar.checkbox) == 3
    assert not any(c.value or c.disabled for c in at.sidebar.checkbox)  # both versions cleared, nothing greyed out


def test_screen_marks_a_quote_that_was_not_found(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    run = sample_run()
    finding = run.critics[0].review.findings[0]
    finding.quote, finding.quote_not_found = "made-up words", True
    append_run(run, "Audit export", ARTIFACT, "m", path=tmp_path / "runs.jsonl")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.checkbox(key="pick_r-0001").check().run()
    assert not at.exception
    cards = " ".join(m.value for m in at.main.markdown if "pra-card" in m.value)
    assert cards.count("Quote not found in your text") == 1 and "made-up words" not in cards


def test_background_is_saved_restored_and_cleared(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: ScriptedClient(referee_replies=[referee_reply("Rework")]))
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.text_area(key="artifact_text").input(ARTIFACT).run()
    at.text_area(key="background").input("Pilot with two banks.").run()
    at.toggle(key="deep").set_value(True).run()
    at.button[0].click().run()
    assert not at.exception
    assert json.loads((tmp_path / "runs.jsonl").read_text())["context"]["background"] == "Pilot with two banks."

    at.button(key="start_fresh").click().run()
    assert at.text_area(key="background").value == ""
    at.checkbox(key="pick_r-0001").check().run()
    at.button(key="load_text").click().run()
    assert not at.exception
    assert at.text_area(key="background").value == "Pilot with two banks."


def test_runs_with_different_context_are_marked(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    for background in (None, None, "Pilot with two banks."):
        run = run_review(ScriptedClient(referee_replies=[referee_reply("Rework")]), "m", ARTIFACT, "Specification",
                         Context(background=background))
        append_run(run, "Audit export", ARTIFACT, "m", path=tmp_path / "runs.jsonl")

    def marked(*ids):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        for i in ids:
            at.session_state[f"pick_{i}"] = True
        at.run()
        assert not at.exception
        return any("different optional context" in c.value for c in at.caption)

    assert not marked("r-0001", "r-0002")
    assert marked("r-0001", "r-0003")
