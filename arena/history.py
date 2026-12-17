"""Comparing past runs: which runs may be compared, and the story the comparison tells.

Only runs of the same spec and the same type can be compared, because a different type is judged
against a different bar. Runs on exactly the same text answer "Do these runs agree?". Runs on
different versions of the text answer "How did the verdict change?".
"""

from collections import Counter
from datetime import datetime
from typing import Callable, Iterable

from .opinions import VERDICT_ORDER, agreement_summary, split_note


def spec_of(record: dict) -> tuple[str, str]:
    """A spec is its name (from the first heading or line) and the type it was roasted as."""
    return record.get("artifact_name", ""), record.get("artifact_type", "")


def version_numbers(history: Iterable[dict]) -> dict[str, int]:
    """Text ID -> version number within its spec name, in the order the texts were first roasted.

    history must be oldest first.
    """
    per_name: Counter = Counter()
    versions: dict[str, int] = {}
    for r in history:
        sid = r.get("session_id", "")
        if sid not in versions:
            per_name[r.get("artifact_name", "")] += 1
            versions[sid] = per_name[r.get("artifact_name", "")]
    return versions


def choose_lock(ticked: list[dict], previous: tuple[str, str] | None) -> tuple[str, str] | None:
    """The spec and type being compared. Keep the previous one while any ticked run still has it;
    otherwise the oldest ticked run decides. ticked is newest first, as in the table."""
    if not ticked:
        return None
    if previous and any(spec_of(r) == previous for r in ticked):
        return previous
    return spec_of(ticked[-1])


def majority(verdicts: Iterable[str | None]) -> str | None:
    """The most common verdict; on a tie, the stricter one."""
    counts = Counter(v for v in verdicts if v)
    if not counts:
        return None
    return max(counts, key=lambda v: (counts[v], VERDICT_ORDER.index(v)))


def day(timestamp: str) -> str:
    """A logged UTC timestamp as a short local date, e.g. '16 Dec'."""
    try:
        return datetime.fromisoformat(timestamp).astimezone().strftime("%d %b").lstrip("0")
    except (TypeError, ValueError):
        return ""


def compare(records: list[dict], versions: dict[str, int], label: Callable[[dict], str],
            tension: Callable[[dict], str] = lambda r: "") -> dict:
    """The comparison of runs of one spec and type. records: oldest first.

    Returns title, headline, tone ("better", "worse", "same" or None), note_lead, note, and
    groups: a list of (group label or None, [(card label, record)], group summary).
    """
    texts: list[str] = []
    for r in records:
        if r.get("session_id") not in texts:
            texts.append(r.get("session_id"))

    if len(texts) <= 1:
        verdicts = {label(r): r.get("verdict_shown") for r in records}
        tensions = {label(r): tension(r) for r in records if tension(r)}
        split = split_note(verdicts, tensions)
        note = f"{split} Same text, so the difference comes from the models or modes, not from your edits." if split else ""
        return {
            "title": "Do these runs agree?",
            "headline": "Only one run open" if len(records) == 1 else agreement_summary(verdicts),
            "tone": None,
            "note_lead": "Where they split:" if split else "",
            "note": note,
            "groups": [(None, [(label(r), r) for r in records], "")],
        }

    groups, tops, split_inside = [], [], False
    for sid in texts:
        runs = [r for r in records if r.get("session_id") == sid]
        verdicts = {label(r): r.get("verdict_shown") for r in runs}
        summary = "1 run" if len(runs) == 1 else agreement_summary(verdicts)
        split_inside |= len({v for v in verdicts.values() if v}) > 1
        tops.append(majority(verdicts.values()))
        groups.append((f"Version {versions.get(sid, '?')} · {day(runs[0].get('timestamp', ''))}",
                       [(label(r), r) for r in runs], summary))

    first, last = tops[0], tops[-1]
    if not first or not last:
        headline, tone, note = "Not enough verdicts to compare", None, "Some runs did not get a verdict."
    else:
        change = VERDICT_ORDER.index(last) - VERDICT_ORDER.index(first)
        tone = "better" if change < 0 else "worse" if change > 0 else "same"
        headline = {"better": "Better", "worse": "Worse", "same": "No change"}[tone] + f": {first} → {last}"
        note = {
            "better": "The verdict improved after your edits, so your fixes likely landed.",
            "worse": "The verdict got worse after your edits. Open the latest version to see what the critics flagged.",
            "same": "Your edits did not change the verdict. Check whether the top fixes were addressed.",
        }[tone]
        if split_inside:
            note += " Models disagreed within a version, so the change is a rough signal."
    return {"title": "How did the verdict change?", "headline": headline, "tone": tone,
            "note_lead": "These are different versions of your text.", "note": note, "groups": groups}


def saved_text(session: str, history: Iterable[dict]) -> str | None:
    """The text of a Text ID, from any run on it that kept its text (runs before texts were kept did not)."""
    for r in history:
        if r.get("session_id") == session and r.get("artifact_text"):
            return r["artifact_text"]
    return None


def latest_per_model(history: Iterable[dict], session: str, artifact_type: str,
                     model_of: Callable[[dict], str | None]) -> dict[str, dict]:
    """Model id -> the most recent run on this exact text and type. history: oldest first."""
    latest: dict[str, dict] = {}
    for r in history:
        if r.get("session_id") == session and r.get("artifact_type") == artifact_type:
            mid = model_of(r)
            if mid:
                latest[mid] = r
    return latest
