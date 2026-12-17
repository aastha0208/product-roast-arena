"""Consolidate findings: hidden models, checked citations, sections counted by code."""

import json
import re

from arena import consolidate as cons
from arena.review import run_review
from tests.test_referee import ARTIFACT, ScriptedClient, referee_reply


def two_runs():
    run = lambda: run_review(ScriptedClient(referee_replies=[referee_reply("Rework")]), "m", ARTIFACT, "Specification")
    return {"claude": run(), "gpt": run()}


class Judge:
    """A fake judge: replies with whatever the test builds from the finding IDs in the prompt."""

    def __init__(self, *builders):
        self.builders, self.prompts = list(builders), []

    def complete(self, model, system, user):
        self.prompts.append(user)
        ids = re.findall(r"^([A-Z]:[A-Z]+-\d+) ", user, re.M)
        return json.dumps(self.builders.pop(0)(ids))


def pair_up(ids):
    """Group A:x with B:x (the same finding from both models); nothing else."""
    by_own = {}
    for i in ids:
        by_own.setdefault(i.split(":")[1], []).append(i)
    return {"groups": [{"summary": f"Issue {k}", "finding_ids": v} for k, v in by_own.items()], "next_move": "Fix it all."}


def test_models_are_hidden_and_findings_listed():
    runs = two_runs()
    letters, findings = cons.gather(runs, seed=1)
    assert sorted(letters.values()) == ["A", "B"]
    prompt = cons.user_prompt(findings, 2)
    assert "claude" not in prompt.lower() and "gpt" not in prompt.lower()
    assert len(findings) == 2 * sum(len(c.review.findings) for c in runs["claude"].critics if c.status == "ok")


def test_sections_are_counted_by_code_not_by_the_judge():
    runs = two_runs()
    judge = Judge(pair_up)
    result = cons.consolidate(judge, "j", runs, {"claude": "r-0001", "gpt": "r-0002"}, seed=1)
    assert result.warnings == [] and len(judge.prompts) == 1
    assert all(i.section == "all" and i.models == ["claude", "gpt"] for i in result.issues)
    assert {c.model for c in result.issues[0].cites} == {"claude", "gpt"}
    # every finding is cited exactly once
    cited = [(c.model, c.finding_id) for i in result.issues for c in i.cites]
    assert len(cited) == len(set(cited)) == result.finding_count


def test_a_reply_that_drops_findings_is_retried_with_the_problems_listed():
    runs = two_runs()
    lossy = lambda ids: {"groups": [{"summary": "Only one", "finding_ids": ids[:1]}], "next_move": "x"}
    judge = Judge(lossy, pair_up)
    result = cons.consolidate(judge, "j", runs, {"claude": "r-1", "gpt": "r-2"}, seed=2)
    assert len(judge.prompts) == 2 and "are in no group" in judge.prompts[1]
    assert result.warnings == []


def test_after_a_failed_retry_nothing_is_lost_and_the_user_is_warned():
    runs = two_runs()
    bad = lambda ids: {"groups": [{"summary": "One", "finding_ids": [ids[0], "Z:FAKE-9"]}], "next_move": "x"}
    result = cons.consolidate(Judge(bad, bad), "j", runs, {"claude": "r-1", "gpt": "r-2"}, seed=3)
    assert any("do not exist" in w for w in result.warnings)
    assert any("left out of the grouping" in w for w in result.warnings)
    cited = [(c.model, c.finding_id) for i in result.issues for c in i.cites]
    assert len(cited) == len(set(cited)) == result.finding_count  # missing findings listed on their own
    assert {i.section for i in result.issues} == {"one"}


def test_disagreements_keep_both_sides_and_need_two_reviewers():
    runs = two_runs()

    def with_contradiction(ids):
        reply = pair_up(ids)
        a, b = sorted(i for i in ids if i.startswith("A:"))[0], sorted(i for i in ids if i.startswith("B:"))[0]
        reply["contradictions"] = [{"question": "Is setup safe?", "settle": "Ask security.",
                                    "sides": [{"finding_id": a, "says": "No."}, {"finding_id": b, "says": "Yes."}]}]
        return reply

    result = cons.consolidate(Judge(with_contradiction), "j", runs, {"claude": "r-1", "gpt": "r-2"}, seed=4)
    d = result.disagreements[0]
    assert {s.model for s in d.sides} == {"claude", "gpt"} and d.settle == "Ask security."


def test_grid_counts_findings_per_area_and_model():
    runs = two_runs()
    grid = cons.where_they_looked(runs)
    assert grid and all(set(r.counts) == {"claude", "gpt"} for r in grid)
    assert all(r.counts["claude"] == r.counts["gpt"] for r in grid)  # same scripted findings


def test_saved_results_are_found_again_for_the_same_runs(tmp_path):
    runs = two_runs()
    result = cons.consolidate(Judge(pair_up), "j", runs, {"claude": "r-1", "gpt": "r-2"}, seed=5)
    log = tmp_path / "consolidations.jsonl"
    cons.save(result, log)
    assert cons.find({"claude": "r-1", "gpt": "r-2"}, log).next_move == "Fix it all."
    assert cons.find({"claude": "r-1", "gpt": "r-3"}, log) is None  # a newer opinion needs a new consolidation
