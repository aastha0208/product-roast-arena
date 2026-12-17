"""Comparing past runs: what may be compared, and what the comparison says."""

from arena import history as hist


def rec(run_id, verdict, sid="s-1", name="Audit export", type_="Specification", ts="2026-12-16T20:00:00+00:00"):
    return {"run_id": run_id, "verdict_shown": verdict, "session_id": sid, "artifact_name": name,
            "artifact_type": type_, "timestamp": ts}


label = lambda r: r["run_id"]


def test_lock_keeps_the_first_spec_and_type():
    a, b = rec("r-1", "Rework"), rec("r-2", "Proceed", name="Other")
    assert hist.choose_lock([], None) is None
    assert hist.choose_lock([b, a], None) == ("Audit export", "Specification")  # oldest ticked decides
    assert hist.choose_lock([b, a], ("Other", "Specification")) == ("Other", "Specification")  # kept while ticked
    assert hist.spec_of(rec("r-3", "Proceed", type_="Idea")) != hist.spec_of(a)  # same text, other type


def test_versions_are_numbered_per_spec_name_in_order():
    runs = [rec("r-1", "Rework", "s-a"), rec("r-2", "Rework", "s-x", name="Other"),
            rec("r-3", "Proceed", "s-b"), rec("r-4", "Proceed", "s-a")]
    assert hist.version_numbers(runs) == {"s-a": 1, "s-x": 1, "s-b": 2}


def test_majority_breaks_ties_toward_the_stricter_verdict():
    assert hist.majority(["Proceed", "Rework"]) == "Rework"
    assert hist.majority(["Proceed", "Proceed", "Rework"]) == "Proceed"
    assert hist.majority([None]) is None


def test_same_text_asks_whether_runs_agree():
    cmp = hist.compare([rec("r-1", "Rework"), rec("r-2", "Proceed with conditions")], {"s-1": 1}, label)
    assert cmp["title"] == "Do these runs agree?"
    assert cmp["headline"] == "Split: Rework vs Proceed with conditions"
    assert "not from your edits" in cmp["note"] and cmp["groups"][0][0] is None


def test_versions_show_how_the_verdict_changed():
    runs = [rec("r-1", "Rework", "s-a"), rec("r-2", "Proceed with conditions", "s-a"),
            rec("r-3", "Proceed with conditions", "s-b", ts="2026-12-17T10:00:00+00:00")]
    cmp = hist.compare(runs, {"s-a": 1, "s-b": 2}, label)
    assert cmp["title"] == "How did the verdict change?"
    assert cmp["headline"] == "Better: Rework → Proceed with conditions" and cmp["tone"] == "better"
    assert "rough signal" in cmp["note"]  # version 1 was split
    assert [g[0].split(" · ")[0] for g in cmp["groups"]] == ["Version 1", "Version 2"]
    worse = hist.compare([rec("r-1", "Proceed", "s-a"), rec("r-2", "Rework", "s-b")], {"s-a": 1, "s-b": 2}, label)
    assert worse["headline"].startswith("Worse") and worse["tone"] == "worse"
