"""Consolidate findings: hidden models, checked citations, crisp lines, sections and checklist by code."""

import json
import re

from arena import consolidate as cons
from arena.review import run_review
from arena.schemas import Strength
from tests.test_referee import ARTIFACT, ScriptedClient, referee_reply


def two_runs(verdicts=("Rework", "Proceed")):
    runs = {}
    for mid, v in zip(("claude", "gpt"), verdicts):
        run = run_review(ScriptedClient(referee_replies=[referee_reply(v)]), "m", ARTIFACT, "Specification")
        first = next(c for c in run.critics if c.status == "ok" and c.review.findings)
        prefix = first.review.findings[0].id.split("-")[0]
        first.review.strengths = [Strength(id=f"{prefix}-S1", text="Clear scope.")]
        first.review.blocking_question = "Do customers need hourly exports?"
        runs[mid] = run
    return runs


IDS = {"findings": r"^([A-Z]:[A-Z]+-\d+) ", "strengths": r"^([A-Z]:[A-Z]+-S\d+) ",
       "questions": r"^([A-Z]:[A-Z]+-Q) ", "previous": r"^(P\d+) "}


class Judge:
    """A fake judge: replies with whatever the test builds from the IDs in the prompt."""

    def __init__(self, *builders):
        self.builders, self.prompts, self.systems = list(builders), [], []

    def complete(self, model, system, user):
        self.prompts.append(user)
        self.systems.append(system)
        ids = {k: re.findall(rx, user, re.M) for k, rx in IDS.items()}
        return json.dumps(self.builders.pop(0)(ids))


def by_own_id(ids):
    groups = {}
    for i in ids:
        groups.setdefault(i.split(":")[1], []).append(i)
    return groups


def tidy(ids, **extra):
    """A good reply: the same item from both models grouped, short lines, one merged question."""
    reply = {
        "groups": [{"summary": f"Fix {k}.", "finding_ids": v} for k, v in by_own_id(ids["findings"]).items()],
        "strengths": [{"summary": "Clear scope.", "strength_ids": v} for v in by_own_id(ids["strengths"]).values()],
        "open_questions": [{"question": "Do customers need hourly exports?", "ask": "ask 2 customers",
                            "source_ids": ids["questions"], "sides": []}],
        "roast_line": "Three critics, one verdict: those keys are a liability.",
        "next_move": "Swap keys for a granted role, then ask two customers about hourly exports.",
    }
    return reply | extra


IDS_RUNS = {"claude": "r-0001", "gpt": "r-0002"}


def test_models_are_hidden_and_every_item_is_listed():
    runs = two_runs()
    letters, items = cons.gather(runs, seed=1)
    assert sorted(letters.values()) == ["A", "B"]
    prompt = cons.user_prompt(items, 2, [])
    assert "claude" not in prompt.lower() and "gpt" not in prompt.lower()
    assert len(items["strengths"]) == 2 and len(items["questions"]) == 2
    assert "FIXES FROM THE EARLIER VERSION" not in prompt


def test_sections_bottom_line_and_top_three_come_from_code():
    runs = two_runs()
    result = cons.consolidate(Judge(tidy), "j", runs, IDS_RUNS, seed=1)
    assert result.warnings == []
    assert all(i.section == "all" and i.models == ["claude", "gpt"] for i in result.issues)
    cited = [(c.model, c.finding_id) for i in result.issues for c in i.cites]
    assert len(cited) == len(set(cited)) == result.finding_count  # every finding exactly once
    assert result.agreed_strengths()[0].models == ["claude", "gpt"]
    assert result.questions[0].asked_by == 2 and result.questions[0].ask == "ask 2 customers"
    n = len(result.issues)
    assert result.bottom_line() == f"Models split. {n} shared fixes and 1 open question before engineering."
    agreed = result.model_copy(update={"verdicts": {"claude": "Rework", "gpt": "Rework"}})
    assert agreed.bottom_line().startswith("Rework. ")
    assert result.top_three() == result.fixes()[:3]
    assert result.roast_line.startswith("Three critics")


def test_long_lines_filler_words_and_dropped_findings_are_sent_back():
    runs = two_runs()
    sloppy = lambda ids: tidy(ids, groups=[{"summary": "It is crucial to ensure a robust and seamless approach to keys "
                                            "that covers every possible case we can imagine", "finding_ids": ids["findings"][:1]}])
    judge = Judge(sloppy, tidy)
    result = cons.consolidate(judge, "j", runs, IDS_RUNS, seed=2)
    rejected = judge.prompts[1]
    assert "are in no group" in rejected and "over 12 words" in rejected and "Remove these words" in rejected
    assert result.warnings == []


def test_after_a_failed_retry_nothing_is_lost_and_the_user_is_warned():
    runs = two_runs()
    bad = lambda ids: tidy(ids, groups=[{"summary": "One.", "finding_ids": [ids["findings"][0], "Z:FAKE-9"]}])
    result = cons.consolidate(Judge(bad, bad), "j", runs, IDS_RUNS, seed=3)
    assert any("left out of the grouping" in w for w in result.warnings)
    cited = [(c.model, c.finding_id) for i in result.issues for c in i.cites]
    assert len(cited) == len(set(cited)) == result.finding_count  # missing findings listed on their own


def test_disagreements_keep_both_sides_and_need_two_reviewers():
    runs = two_runs()

    def split(ids):
        a = next(i for i in ids["findings"] if i.startswith("A:"))
        b = next(i for i in ids["findings"] if i.startswith("B:"))
        q = {"question": "Is a test button enough?", "ask": "ask security", "source_ids": [],
             "sides": [{"finding_id": a, "says": "No."}, {"finding_id": b, "says": "Yes, if scoped."}]}
        return tidy(ids, open_questions=[q])

    result = cons.consolidate(Judge(split), "j", runs, IDS_RUNS, seed=4)
    q = result.questions[0]
    assert {s.model for s in q.sides} == {"claude", "gpt"} and q.ask == "ask security"


def test_a_newer_version_reports_which_earlier_fixes_landed():
    runs = two_runs()
    earlier = cons.consolidate(Judge(tidy), "j", runs, IDS_RUNS, seed=5, session_id="s-v1",
                               artifact_name="Audit export", artifact_type="Specification")
    n = len(earlier.fixes())

    def progress(ids):
        still = ids["findings"][0]
        prev = [{"id": p, "status": "open" if p == "P1" else "landed", "finding_ids": [still] if p == "P1" else []}
                for p in ids["previous"]]
        return tidy(ids, previous=prev)

    judge = Judge(progress)
    later = cons.consolidate(judge, "j", runs, {"claude": "r-0003", "gpt": "r-0004"}, seed=6, session_id="s-v2",
                             artifact_name="Audit export", artifact_type="Specification", earlier=earlier)
    assert "FIXES FROM THE EARLIER VERSION" in judge.prompts[0] and "Earlier version" in judge.systems[0]
    assert later.progress.still_open == [earlier.fixes()[0].summary]
    assert len(later.progress.landed) == n - 1
    assert sum(i.carried for i in later.issues) == 1


def test_saved_results_earlier_versions_and_ticks(tmp_path):
    runs = two_runs()
    log = tmp_path / "consolidations.jsonl"
    v1 = cons.consolidate(Judge(tidy), "j", runs, IDS_RUNS, seed=7, session_id="s-v1",
                          artifact_name="Audit export", artifact_type="Specification")
    cons.save(v1, log)
    assert cons.find(IDS_RUNS, log).next_move == v1.next_move
    assert cons.find({"claude": "r-0001", "gpt": "r-0009"}, log) is None  # a newer opinion needs a new consolidation
    assert cons.earlier_version("s-v2", "Audit export", "Specification", log).session_id == "s-v1"
    assert cons.earlier_version("s-v1", "Audit export", "Specification", log) is None  # same text is not earlier
    assert cons.earlier_version("s-v2", "Audit export", "Idea", log) is None  # another type is judged differently
    ticks = tmp_path / "checklist.json"
    cons.set_ticked(v1.key, "Fix SEC-1.", True, ticks)
    cons.set_ticked(v1.key, "Fix ENG-1.", True, ticks)
    cons.set_ticked(v1.key, "Fix ENG-1.", False, ticks)
    assert cons.ticked(v1.key, ticks) == {"Fix SEC-1."}


def test_critics_report_strengths_with_checked_quotes():
    from arena.critic import check_review
    from arena.personas import load_persona
    from arena.schemas import ModelReview
    persona = load_persona("gatekeeper")
    review = ModelReview.model_validate({
        "severity": "Major", "headline": "h", "findings": [],
        "strengths": [{"text": "Exports go to storage the customer owns.", "quote": ARTIFACT.split("\n")[0][:20]},
                      {"text": "Made-up quote.", "quote": "words that are not in the text"}]})
    checked = check_review(review, persona, ARTIFACT)
    assert [s.id for s in checked.strengths] == ["SEC-S1", "SEC-S2"]
    assert checked.strengths[0].quote and not checked.strengths[0].quote_not_found
    assert checked.strengths[1].quote is None and checked.strengths[1].quote_not_found
    old = ModelReview.model_validate({"severity": "Minor", "headline": "h", "findings": []})
    assert check_review(old, persona, ARTIFACT).strengths == []  # runs from before strengths still work
