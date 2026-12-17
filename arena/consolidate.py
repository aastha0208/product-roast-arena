"""Consolidate findings: one list of everything several models found on the same text.

Code does everything that can be counted or checked; one AI call does the one thing code can't,
which is recognising that two differently worded findings make the same point.

1. Gather every critic finding from each model's latest opinion.
2. Hide the models as A, B, C in random order, and leave out anything that shows a model's
   style or stance (roast lines, headlines, verdicts).
3. Count findings per critic area and model ("Where they looked"). Code only.
4. Ask the judge model to group findings that make the same point, list contradictions, and
   write one combined next move. It must never say which reviewer is right.
5. Check the reply: every finding ID must exist and every finding must be used exactly once.
   One retry with the problems listed; if that fails too, repair the reply and warn.
6. Sort groups into "all raised", "some raised" and "unique catches" by counting models in code.
"""

import json
import random
import string
import time
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from .jsonreply import extract_json
from .llm import ChatClient
from .schemas import ReviewRun

PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "consolidate.md").read_text(encoding="utf-8")
DEFAULT_LOG = Path("consolidations.jsonl")
SEVERITY_RANK = {"Critical": 0, "Major": 1, "Minor": 2, "No material concern": 3}
SECTION_ORDER = {"all": 0, "some": 1, "one": 2}


# --- What the judge model replies ---------------------------------------------------

class ReplyGroup(BaseModel):
    summary: str = Field(min_length=1)
    finding_ids: list[str] = Field(min_length=1)


class ReplySide(BaseModel):
    finding_id: str
    says: str = Field(min_length=1)


class ReplyContradiction(BaseModel):
    question: str = Field(min_length=1)
    sides: list[ReplySide] = Field(min_length=2)
    settle: str = Field(min_length=1)


class Reply(BaseModel):
    groups: list[ReplyGroup]
    contradictions: list[ReplyContradiction] = Field(default_factory=list)
    next_move: str = Field(min_length=1)


# --- What the app shows and saves ------------------------------------------------------

class Cite(BaseModel):
    model: str  # model id, e.g. "gpt"
    finding_id: str  # the finding's own ID in that model's run, e.g. "SEC-1"


class Issue(BaseModel):
    summary: str
    section: str  # "all", "some" or "one"
    models: list[str]
    cites: list[Cite]
    quote: str | None = None
    severity: str = "Minor"


class Side(BaseModel):
    model: str
    finding_id: str
    says: str


class Disagreement(BaseModel):
    question: str
    sides: list[Side]
    settle: str


class GridRow(BaseModel):
    critic: str
    area: str
    counts: dict[str, int]


class Consolidation(BaseModel):
    run_ids: dict[str, str]  # model id -> run id it was built from
    judge_model: str
    finding_count: int
    issues: list[Issue]
    disagreements: list[Disagreement]
    next_move: str
    grid: list[GridRow]
    warnings: list[str] = Field(default_factory=list)
    created: str = ""
    seconds: float = 0.0

    def count(self, section: str) -> int:
        return sum(1 for i in self.issues if i.section == section)


# --- Steps -------------------------------------------------------------------------------

def gather(runs: dict[str, ReviewRun], seed: int | None = None) -> tuple[dict[str, str], list[dict]]:
    """Hide the models: model id -> letter in random order, and every finding with a hidden ID."""
    ids = list(runs)
    random.Random(seed).shuffle(ids)
    letters = dict(zip(ids, string.ascii_uppercase))
    findings = []
    for mid in ids:
        for critic in runs[mid].critics:
            if critic.status != "ok" or not critic.review:
                continue
            for f in critic.review.findings:
                findings.append({
                    "hidden_id": f"{letters[mid]}:{f.id}", "model": mid, "finding_id": f.id,
                    "critic": critic.review.persona_name, "role": critic.review.role, "area": f.category,
                    "text": f.text, "quote": f.quote if f.quote and not f.quote_not_found else None,
                    "severity": critic.review.severity,
                })
    findings.sort(key=lambda x: x["hidden_id"])
    return letters, findings


def where_they_looked(runs: dict[str, ReviewRun]) -> list[GridRow]:
    """Findings per critic area and model, in the critics' order. Areas nobody raised are left out."""
    rows: dict[tuple[str, str], dict[str, int]] = {}
    for mid, run in runs.items():
        for critic in run.critics:
            if critic.status != "ok" or not critic.review:
                continue
            for f in critic.review.findings:
                counts = rows.setdefault((critic.review.persona_name, f.category), {m: 0 for m in runs})
                counts[mid] += 1
    return [GridRow(critic=critic, area=area, counts=counts) for (critic, area), counts in rows.items()]


def user_prompt(findings: list[dict], reviewers: int) -> str:
    lines = [f"{reviewers} reviewers. {len(findings)} findings. Use every finding ID exactly once in groups.", ""]
    for f in findings:
        quote = f' Quote from the text: "{f["quote"]}"' if f["quote"] else ""
        lines.append(f'{f["hidden_id"]} [{f["role"]} · {f["area"]}] {f["text"]}{quote}')
    return "\n".join(lines)


def problems(reply: Reply, known: set[str]) -> list[str]:
    """Everything wrong with a reply, as sentences the judge can act on. Empty means it passed."""
    used = [i for g in reply.groups for i in g.finding_ids]
    found = []
    unknown = sorted(set(used) - known)
    if unknown:
        found.append(f"Unknown finding IDs: {unknown}.")
    twice = sorted({i for i in used if used.count(i) > 1})
    if twice:
        found.append(f"These findings are in more than one group: {twice}. Use each exactly once.")
    missing = sorted(known - set(used))
    if missing:
        found.append(f"These findings are in no group: {missing}. Add each to a group, alone if nothing matches.")
    for c in reply.contradictions:
        bad = [s.finding_id for s in c.sides if s.finding_id not in known]
        if bad:
            found.append(f"Contradiction '{c.question}' cites unknown finding IDs: {bad}.")
        elif len({s.finding_id.split(":")[0] for s in c.sides}) < 2:
            found.append(f"Contradiction '{c.question}' must cite findings from at least two reviewers.")
    return found


def parse(raw: str) -> Reply:
    try:
        return Reply.model_validate(extract_json(raw))
    except ValidationError as e:
        raise ValueError(f"Reply did not match the format: {e}") from e


def repair(reply: Reply, known: set[str], findings: dict[str, dict]) -> tuple[Reply, list[str]]:
    """Last resort after a retry: drop unknown and repeated IDs, add missing findings on their own, and say so."""
    warnings, seen, groups = [], set(), []
    for g in reply.groups:
        ids = [i for i in g.finding_ids if i in known and i not in seen]
        seen.update(ids)
        if ids:
            groups.append(ReplyGroup(summary=g.summary, finding_ids=ids))
    dropped = sorted({i for g in reply.groups for i in g.finding_ids} - known)
    if dropped:
        warnings.append(f"Ignored {len(dropped)} finding IDs that do not exist.")
    missing = sorted(known - seen)
    for i in missing:
        groups.append(ReplyGroup(summary=findings[i]["text"], finding_ids=[i]))
    if missing:
        warnings.append(f"{len(missing)} findings were left out of the grouping and are listed on their own.")
    contradictions = [c for c in reply.contradictions
                      if all(s.finding_id in known for s in c.sides) and len({s.finding_id.split(":")[0] for s in c.sides}) > 1]
    if len(contradictions) < len(reply.contradictions):
        warnings.append("A disagreement with wrong citations was left out.")
    return Reply(groups=groups, contradictions=contradictions, next_move=reply.next_move), warnings


def ask(client: ChatClient, model: str, user: str, known: set[str], findings: dict[str, dict]) -> tuple[Reply, list[str]]:
    """One call, one retry listing the problems, then repair with warnings. Raises only if no reply parses."""
    raw = client.complete(model, PROMPT, user)
    try:
        reply = parse(raw)
        issues = problems(reply, known)
    except ValueError as e:
        reply, issues = None, [str(e)]
    if not issues:
        return reply, []
    retry = (f"{user}\n\nYour previous reply was rejected:\n- " + "\n- ".join(issues)
             + "\nReply again with one valid JSON object only.")
    try:
        second = parse(client.complete(model, PROMPT, retry))
    except ValueError:
        if reply is None:
            raise
        second = reply
    if not problems(second, known):
        return second, []
    return repair(second, known, findings)


def consolidate(client: ChatClient, model: str, runs: dict[str, ReviewRun], run_ids: dict[str, str],
                seed: int | None = None) -> Consolidation:
    started = time.monotonic()
    letters, findings = gather(runs, seed)
    by_hidden = {f["hidden_id"]: f for f in findings}
    known = set(by_hidden)
    reply, warnings = ask(client, model, user_prompt(findings, len(runs)), known, by_hidden)

    total = len(runs)
    issues = []
    for g in reply.groups:
        members = [by_hidden[i] for i in g.finding_ids]
        models = [m for m in runs if any(f["model"] == m for f in members)]  # list order, not hidden order
        section = "all" if len(models) == total else "some" if len(models) > 1 else "one"
        quote = next((f["quote"] for f in members if f["quote"]), None)
        severity = min((f["severity"] for f in members), key=lambda s: SEVERITY_RANK.get(s, 9))
        cites = sorted((Cite(model=f["model"], finding_id=f["finding_id"]) for f in members),
                       key=lambda c: (list(runs).index(c.model), c.finding_id))
        issues.append(Issue(summary=g.summary, section=section, models=models, cites=cites, quote=quote, severity=severity))
    issues.sort(key=lambda i: (SECTION_ORDER[i.section], SEVERITY_RANK.get(i.severity, 9), -len(i.cites)))
    disagreements = [Disagreement(question=c.question, settle=c.settle,
                                  sides=[Side(model=by_hidden[s.finding_id]["model"],
                                              finding_id=by_hidden[s.finding_id]["finding_id"], says=s.says)
                                         for s in c.sides])
                     for c in reply.contradictions]
    return Consolidation(
        run_ids=run_ids, judge_model=model, finding_count=len(findings), issues=issues,
        disagreements=disagreements, next_move=reply.next_move, grid=where_they_looked(runs), warnings=warnings,
        created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        seconds=round(time.monotonic() - started, 1),
    )


# --- Saved so reopening costs nothing ----------------------------------------------------

def save(result: Consolidation, path: Path = DEFAULT_LOG) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(result.model_dump_json() + "\n")


def find(run_ids: dict[str, str], path: Path = DEFAULT_LOG) -> Consolidation | None:
    """The latest saved consolidation of exactly these runs."""
    if not path.exists():
        return None
    match = None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        if data.get("run_ids") == run_ids:
            match = data
    return Consolidation.model_validate(match) if match else None
