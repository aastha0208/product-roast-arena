"""The combined report: the consolidated view and every model's review in one file. No API calls."""

import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from arena import consolidate as cons
from arena.report import combined_filename, combined_markdown, to_markdown
from arena.runlog import append_run, session_id
from tests.test_consolidate import IDS_RUNS, Judge, tidy, two_runs
from tests.test_referee import ARTIFACT

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"claude": "Claude", "gpt": "GPT"}


def consolidated(runs, **extra):
    return cons.consolidate(Judge(lambda ids: tidy(ids, **extra)), "judge-m", runs, IDS_RUNS, seed=1,
                            session_id=session_id(ARTIFACT), artifact_name="Audit export", artifact_type="Specification")


def test_the_file_has_the_consolidated_view_then_every_review():
    runs = two_runs()
    c = consolidated(runs)
    done = c.fixes()[0].summary
    md = combined_markdown(c, runs, NAMES, {done}, version=2)
    order = ["# Combined roast: Audit export", "**Bottom line:**", "## What's working", "## What to fix", "## Open questions",
             "## Next move", "## Full review: Claude", "## Full review: GPT"]
    places = [md.index(part) for part in order]
    assert places == sorted(places)
    assert c.bottom_line() in md and "**Version:** V2" in md
    assert f"- [x] {done}" in md and md.count("- [x]") == 1
    assert md.count("- [ ]") == len(c.fixes()) - 1  # every fix is there, not only the top three


def test_every_source_can_be_looked_up_in_that_models_review():
    runs = two_runs()
    c = consolidated(runs)
    md = combined_markdown(c, runs, NAMES, set())
    cites = [x for item in [*c.issues, *c.agreed_strengths(), *c.questions] for x in item.cites]
    assert cites
    for x in cites:
        review = md.split(f"## Full review: {NAMES[x.model]}")[1].split("## Full review:")[0]
        assert f"**{x.finding_id}**" in review or f"({x.finding_id}):**" in review, x


def test_whats_working_is_left_out_when_no_strength_is_shared():
    runs = two_runs()
    for run in runs.values():
        for critic in run.critics:
            critic.review.strengths = []
    assert "What's working" not in combined_markdown(consolidated(runs), runs, NAMES, set())


def test_one_models_report_lists_its_strengths():
    assert "-S1** · Strength: Clear scope." in to_markdown(two_runs()["claude"], "Audit export", "m")


def test_filename_is_safe():
    assert combined_filename("Audit / export: v2?", 3) == "roast-combined-audit-export-v2-v3.md"
    assert combined_filename("../..") == "roast-combined-your-text.md"


def test_the_screen_offers_the_file_and_ticks_reach_it(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setenv("LLM_MODEL", "claude-sonnet-5-5")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    runs = two_runs()
    for mid, model in (("claude", "claude-sonnet-5-5"), ("gpt", "gpt-6.2-sol")):
        for critic in runs[mid].critics:
            critic.model = model
        runs[mid].referee.model = model
        append_run(runs[mid], "Audit export", ARTIFACT, model, path=tmp_path / "runs.jsonl")
    cons.save(consolidated(runs, next_move="Charge $5 :red[now] ![x](http://example.com/x.png)"))
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.checkbox(key="pick_r-0001").check().run()
    assert not [d for d in at.get("download_button") if "combined" in d.proto.label]  # one model: nothing to combine
    at.checkbox(key="pick_r-0002").check().run()
    assert not at.exception
    assert [d for d in at.get("download_button") if d.proto.label == "Download combined report"]

    next(t for t in at.toggle if t.label == "Preview the file").set_value(True).run()
    assert not at.exception
    raw = next(x.value for x in at.code if x.value.startswith("# Combined roast"))
    assert "- [x]" not in raw and "V1" in raw
    shown = next(m.value for m in at.markdown if m.value.startswith("# Combined roast"))
    assert r"\$5 \:red[now] ![x]\(http" in shown  # shown as plain text, never as a picture or colour

    next(b for b in at.main.checkbox if str(b.key).startswith("tick_")).check().run()
    raw = next(x.value for x in at.code if x.value.startswith("# Combined roast"))
    assert len(re.findall(r"^- \[x\]", raw, re.M)) == 1
