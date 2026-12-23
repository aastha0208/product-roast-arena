"""Every review is appended to runs.jsonl, so runs can be compared later.

Runs on the same artifact text share a session ID.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .schemas import ReviewRun

PROMPT_VERSION = "v1.4"  # v1.1: critics also name strengths; v1.2: The Referee gets a definition of each verdict;
# v1.3: in a deep roast the critics also get the optional context, and The Referee names a critic that did not answer;
# v1.4: the optional context can include background notes from the author
DEFAULT_LOG = Path("runs.jsonl")


def artifact_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def session_id(text: str) -> str:
    return "s-" + artifact_hash(text)[:8]


def append_run(run: ReviewRun, artifact_name: str, artifact_text: str, model: str,
               seconds: float = 0.0, path: Path = DEFAULT_LOG) -> dict:
    existing = sum(1 for _ in path.open(encoding="utf-8")) if path.exists() else 0
    record = {
        "session_id": session_id(artifact_text),
        "run_id": f"r-{existing + 1:04d}",
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "artifact_name": artifact_name,
        "artifact_type": run.artifact_type,
        "artifact_hash": artifact_hash(artifact_text),
        "artifact_text": artifact_text,  # so a past run can be reloaded; the log never leaves this computer
        "context": run.context.model_dump(),
        "mode": run.mode,
        "models": {c.persona_id: c.model for c in run.critics} | ({"referee": run.referee.model} if run.referee else {}),
        "prompt_version": PROMPT_VERSION,
        "seconds": round(seconds, 1),
        "verdict_from_model": run.referee.verdict.verdict if run.referee and run.referee.status == "ok" else None,
        "verdict_shown": run.verdict_shown,
        "rule_override": run.rule_override,
        "finding_count": sum(len(c.review.findings) for c in run.critics if c.status == "ok"),
        "run": run.model_dump(),
        "labels": {},
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record


def runs_for(artifact_text: str, path: Path = DEFAULT_LOG) -> list[dict]:
    """Every logged run on this exact text, oldest first."""
    if not path.exists():
        return []
    sid = session_id(artifact_text)
    runs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("session_id") == sid:
            runs.append(record)
    return runs


def all_runs(path: Path = DEFAULT_LOG) -> list[dict]:
    """Every logged run, oldest first. Lines that are not valid JSON are skipped."""
    if not path.exists():
        return []
    runs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            runs.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return runs


def local_time(timestamp: str) -> str:
    """A logged UTC timestamp as local date and time, e.g. '2026-12-16 21:04'."""
    try:
        return datetime.fromisoformat(timestamp).astimezone().strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return ""
