"""Consolidate findings: one crisp list of everything several models found on the same text.

Code does everything that can be counted or checked; one AI call does what code can't: recognising
that two differently worded findings make the same point, and writing short plain lines.

1. Gather every finding, strength and question from each model's latest opinion.
2. Hide the models as A, B, C in random order. Leave out what shows a model's style or stance
   (roast lines, headlines, verdicts).
3. Ask the judge model to group findings and strengths, merge questions, keep both sides of any
   contradiction, and write short lines. It never says which reviewer is right.
   For a newer version of a spec that was consolidated before, it also marks each earlier fix as
   landed or still open, citing the findings that still raise it.
4. Check the reply: every ID exists, every finding and strength is used exactly once, lines are
   short and free of filler words. One retry with the problems listed; then repair and warn.
5. Code decides the sections (raised by all, by some, unique), the bottom line and the top three.
"""

import json
import random
import re
import string
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from .jsonreply import extract_json
from .llm import ChatClient
from .schemas import VERDICT_ORDER, CriticReview, ReviewRun

PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "consolidate.md").read_text(encoding="utf-8")
DEFAULT_LOG = Path("consolidations.jsonl")
CHECKLIST = Path("checklist.json")
SEVERITY_RANK = {"Critical": 0, "Major": 1, "Minor": 2, "No material concern": 3}
SECTION_ORDER = {"all": 0, "some": 1, "one": 2}
FILLER = ("crucial", "robust", "leverage", "ensure", "seamless", "comprehensive", "holistic", "streamline",
          "delve", "it's important to note")
LIMITS = {"line": 14, "roast": 18, "next": 35}  # a little slack over the 12 / 15 / 30 asked for

PREVIOUS_RULES = """Earlier version
- The author edited an earlier version of this text. Its fixes are listed as P1, P2 and so on.
  For each, decide from the new findings whether it is still raised: "open" with the new finding
  IDs that still raise it, or "landed" if no new finding raises it. Use every P ID exactly once.

"""
PREVIOUS_SHAPE = ',\n  "previous": [{"id": "P1", "status": "landed", "finding_ids": []}]'


# --- What the judge model replies ---------------------------------------------------

class ReplyGroup(BaseModel):
    summary: str = Field(min_length=1)
    finding_ids: list[str] = Field(min_length=1)


class ReplyStrength(BaseModel):
    summary: str = Field(min_length=1)
    strength_ids: list[str] = Field(min_length=1)


class ReplySide(BaseModel):
    finding_id: str
    says: str = Field(min_length=1)


class ReplyQuestion(BaseModel):
    question: str = Field(min_length=1)
    ask: str = ""
    source_ids: list[str] = Field(default_factory=list)
    sides: list[ReplySide] = Field(default_factory=list)


class ReplyPrevious(BaseModel):
    id: str
    status: str  # "landed" or "open"
    finding_ids: list[str] = Field(default_factory=list)


class Reply(BaseModel):
    groups: list[ReplyGroup]
    strengths: list[ReplyStrength] = Field(default_factory=list)
    open_questions: list[ReplyQuestion] = Field(default_factory=list)
    roast_line: str = ""
    next_move: str = Field(min_length=1)
    previous: list[ReplyPrevious] = Field(default_factory=list)


# --- What the app shows and saves ------------------------------------------------------

class Cite(BaseModel):
    model: str  # model id, e.g. "gpt"
    finding_id: str  # the item's own ID in that model's run, e.g. "SEC-1" or "SEC-S1"


class Issue(BaseModel):
    summary: str
    section: str  # "all", "some" or "one"
    models: list[str]
    cites: list[Cite]
    quote: str | None = None
    severity: str = "Minor"
    carried: bool = False  # still open from the earlier version


class StrengthItem(BaseModel):
    summary: str
    models: list[str]
    cites: list[Cite]
    quote: str | None = None


class Side(BaseModel):
    model: str
    finding_id: str
    says: str


class Question(BaseModel):
    question: str
    ask: str = ""
    asked_by: int = 1  # how many critics asked it
    cites: list[Cite] = Field(default_factory=list)
    sides: list[Side] = Field(default_factory=list)


class Progress(BaseModel):
    """How the fixes from the earlier version fared."""

    session_id: str
    landed: list[str]
    still_open: list[str]


class Consolidation(BaseModel):
    run_ids: dict[str, str]  # model id -> run id it was built from
    judge_model: str
    finding_count: int
    issues: list[Issue]
    next_move: str
    strengths: list[StrengthItem] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    roast_line: str = ""
    verdicts: dict[str, str | None] = Field(default_factory=dict)
    session_id: str = ""
    artifact_name: str = ""
    artifact_type: str = ""
    progress: Progress | None = None
    warnings: list[str] = Field(default_factory=list)
    created: str = ""
    seconds: float = 0.0

    def count(self, section: str) -> int:
        return sum(1 for i in self.issues if i.section == section)

    @property
    def key(self) -> str:
        return "|".join(f"{m}:{r}" for m, r in sorted(self.run_ids.items()))

    def fixes(self) -> list[Issue]:
        """Issues in reading order: raised by all, by some, then unique; worse first."""
        return sorted(self.issues, key=lambda i: (SECTION_ORDER[i.section], SEVERITY_RANK.get(i.severity, 9), -len(i.cites)))

    def top_three(self) -> list[Issue]:
        return self.fixes()[:3]

    def agreed_strengths(self) -> list[StrengthItem]:
        return [s for s in self.strengths if len(s.models) > 1]

    def majority_verdict(self) -> str | None:
        counts = Counter(v for v in self.verdicts.values() if v)
        if not counts:
            return None
        return max(counts, key=lambda v: (counts[v], VERDICT_ORDER.index(v)))

    def bottom_line(self) -> str:
        """Written by code, so it always matches the lists below it."""
        counts = Counter(v for v in self.verdicts.values() if v)
        top = counts.most_common(2)
        split = len(top) > 1 and top[0][1] == top[1][1]
        verdict = "Models split" if split else (self.majority_verdict() or "No verdict")
        shared = self.count("all") + self.count("some")
        questions = len(self.questions)
        fixes = f"{shared} shared {'fix' if shared == 1 else 'fixes'}"
        asks = f"{questions} open {'question' if questions == 1 else 'questions'}"
        if verdict == "Proceed" and not shared:
            return "Proceed. Nothing shared blocks engineering."
        return f"{verdict}. {fixes} and {asks} before engineering."


# --- Steps -------------------------------------------------------------------------------

def question_id(review: CriticReview) -> str:
    """The ID of a critic's blocking question, such as SEC-Q."""
    items = [*review.findings, *review.strengths]
    return f"{items[0].id.split('-')[0] if items else review.persona_id.upper()}-Q"


def gather(runs: dict[str, ReviewRun], seed: int | None = None) -> tuple[dict[str, str], dict[str, list[dict]]]:
    """Hide the models (model id -> letter, random order) and list every item with a hidden ID."""
    ids = list(runs)
    random.Random(seed).shuffle(ids)
    letters = dict(zip(ids, string.ascii_uppercase))
    items: dict[str, list[dict]] = {"findings": [], "strengths": [], "questions": []}
    for mid in ids:
        for critic in runs[mid].critics:
            review = critic.review
            if critic.status != "ok" or not review:
                continue
            base = {"model": mid, "critic": review.persona_name, "role": review.role, "severity": review.severity}
            for f in review.findings:
                items["findings"].append(base | {"hidden_id": f"{letters[mid]}:{f.id}", "item_id": f.id, "area": f.category,
                                                 "text": f.text, "quote": f.quote if f.quote and not f.quote_not_found else None})
            for s in review.strengths:
                items["strengths"].append(base | {"hidden_id": f"{letters[mid]}:{s.id}", "item_id": s.id,
                                                  "text": s.text, "quote": s.quote})
            if review.blocking_question:
                qid = question_id(review)
                items["questions"].append(base | {"hidden_id": f"{letters[mid]}:{qid}", "item_id": qid,
                                                  "text": review.blocking_question})
    for kind in items:
        items[kind].sort(key=lambda x: x["hidden_id"])
    return letters, items


def user_prompt(items: dict[str, list[dict]], reviewers: int, previous: list[str]) -> str:
    lines = [f"{reviewers} reviewers. Use every finding ID and every strength ID exactly once.", "", "FINDINGS"]
    for f in items["findings"]:
        quote = f' Quote: "{f["quote"]}"' if f["quote"] else ""
        lines.append(f'{f["hidden_id"]} [{f["role"]} · {f["area"]}] {f["text"]}{quote}')
    lines += ["", "STRENGTHS"] + [f'{s["hidden_id"]} [{s["role"]}] {s["text"]}' for s in items["strengths"]]
    lines += ["", "QUESTIONS"] + [f'{q["hidden_id"]} [{q["role"]}] {q["text"]}' for q in items["questions"]]
    if previous:
        lines += ["", "FIXES FROM THE EARLIER VERSION"] + [f"P{i} {text}" for i, text in enumerate(previous, 1)]
    return "\n".join(lines)


def system_prompt(has_previous: bool) -> str:
    return (PROMPT.replace("{previous_rules}", PREVIOUS_RULES if has_previous else "")
            .replace("{previous_shape}", PREVIOUS_SHAPE if has_previous else ""))


def _words(text: str) -> int:
    return len(text.split())


def problems(reply: Reply, known: dict[str, set[str]], previous: int) -> list[str]:
    """Everything wrong with a reply, as sentences the judge can act on. Empty means it passed."""
    found = []
    for kind, used in (("finding", [i for g in reply.groups for i in g.finding_ids]),
                       ("strength", [i for s in reply.strengths for i in s.strength_ids])):
        ids = known[kind + "s"]
        unknown = sorted(set(used) - ids)
        if unknown:
            found.append(f"Unknown {kind} IDs: {unknown}.")
        twice = sorted({i for i in used if used.count(i) > 1})
        if twice:
            found.append(f"These {kind}s are in more than one group: {twice}. Use each exactly once.")
        missing = sorted(ids - set(used))
        if missing:
            found.append(f"These {kind}s are in no group: {missing}. Add each, alone if nothing matches.")
    every_id = known["findings"] | known["strengths"] | known["questions"]
    for q in reply.open_questions:
        bad = [i for i in q.source_ids + [s.finding_id for s in q.sides] if i not in every_id]
        if bad:
            found.append(f"Question '{q.question}' cites unknown IDs: {bad}.")
        if q.sides and len({s.finding_id.split(":")[0] for s in q.sides}) < 2:
            found.append(f"Question '{q.question}' has sides from only one reviewer; sides need two reviewers.")
    if previous:
        got = [p.id for p in reply.previous]
        expected = {f"P{i}" for i in range(1, previous + 1)}
        if sorted(got) != sorted(expected):
            found.append(f"'previous' must list each of {sorted(expected)} exactly once.")
        for p in reply.previous:
            if p.status not in ("landed", "open"):
                found.append(f"{p.id}: status must be 'landed' or 'open'.")
            if p.status == "open" and not p.finding_ids:
                found.append(f"{p.id} is open: cite the new finding IDs that still raise it.")
            bad = [i for i in p.finding_ids if i not in known["findings"]]
            if bad:
                found.append(f"{p.id} cites unknown finding IDs: {bad}.")
    lines = ([g.summary for g in reply.groups] + [s.summary for s in reply.strengths]
             + [q.question for q in reply.open_questions] + [s.says for q in reply.open_questions for s in q.sides])
    long_lines = [line for line in lines if _words(line) > LIMITS["line"]]
    if long_lines:
        found.append(f"These lines are over 12 words; shorten them: {long_lines[:4]}")
    if _words(reply.roast_line) > LIMITS["roast"]:
        found.append("roast_line is over 15 words.")
    if _words(reply.next_move) > LIMITS["next"]:
        found.append("next_move is over 30 words.")
    text = " ".join(lines + [reply.roast_line, reply.next_move]).lower()
    filler = [w for w in FILLER if re.search(rf"\b{re.escape(w)}", text)]
    if filler:
        found.append(f"Remove these words: {filler}.")
    return found


def parse(raw: str) -> Reply:
    try:
        return Reply.model_validate(extract_json(raw))
    except ValidationError as e:
        raise ValueError(f"Reply did not match the format: {e}") from e


def repair(reply: Reply, known: dict[str, set[str]], by_hidden: dict[str, dict], previous: int) -> tuple[Reply, list[str]]:
    """Last resort after a retry: drop unknown and repeated IDs, add missing items on their own, and say so.
    Lines that are a little long are kept: a long line is better than a lost point."""
    warnings = []

    def fix(groups, attr, kind):
        seen, kept = set(), []
        for g in groups:
            ids = [i for i in getattr(g, attr) if i in known[kind] and i not in seen]
            seen.update(ids)
            if ids:
                kept.append(g.model_copy(update={attr: ids}))
        missing = sorted(known[kind] - seen)
        cls = ReplyGroup if attr == "finding_ids" else ReplyStrength
        for i in missing:
            kept.append(cls.model_validate({"summary": by_hidden[i]["text"], attr: [i]}))
        if missing:
            warnings.append(f"{len(missing)} {kind} were left out of the grouping and are listed on their own.")
        return kept

    groups = fix(reply.groups, "finding_ids", "findings")
    strengths = fix(reply.strengths, "strength_ids", "strengths")
    every_id = known["findings"] | known["strengths"] | known["questions"]
    questions = [q for q in reply.open_questions
                 if all(i in every_id for i in q.source_ids + [s.finding_id for s in q.sides])
                 and (not q.sides or len({s.finding_id.split(":")[0] for s in q.sides}) > 1)]
    if len(questions) < len(reply.open_questions):
        warnings.append("An open question with wrong citations was left out.")
    prev = []
    if previous:
        by_id = {p.id: p for p in reply.previous}
        for i in range(1, previous + 1):
            p = by_id.get(f"P{i}")
            ids = [x for x in (p.finding_ids if p else []) if x in known["findings"]]
            prev.append(ReplyPrevious(id=f"P{i}", status="open" if (p and p.status == "open" and ids) else
                                      ("landed" if p and p.status == "landed" else "unknown"), finding_ids=ids))
        if any(p.status == "unknown" for p in prev):
            warnings.append("Some earlier fixes could not be checked against this version.")
    return Reply(groups=groups, strengths=strengths, open_questions=questions, roast_line=reply.roast_line,
                 next_move=reply.next_move, previous=prev), warnings


def ask(client: ChatClient, model: str, system: str, user: str, known: dict[str, set[str]],
        by_hidden: dict[str, dict], previous: int) -> tuple[Reply, list[str]]:
    """One call, one retry listing the problems, then repair with warnings. Raises only if no reply parses."""
    raw = client.complete(model, system, user)
    try:
        reply = parse(raw)
        issues = problems(reply, known, previous)
    except ValueError as e:
        reply, issues = None, [str(e)]
    if not issues:
        return reply, []
    retry = (f"{user}\n\nYour previous reply was rejected:\n- " + "\n- ".join(issues)
             + "\nReply again with one valid JSON object only.")
    try:
        second = parse(client.complete(model, system, retry))
    except ValueError:
        if reply is None:
            raise
        second = reply
    if not problems(second, known, previous):
        return second, []
    return repair(second, known, by_hidden, previous)


def consolidate(client: ChatClient, model: str, runs: dict[str, ReviewRun], run_ids: dict[str, str],
                seed: int | None = None, session_id: str = "", artifact_name: str = "", artifact_type: str = "",
                earlier: "Consolidation | None" = None) -> Consolidation:
    started = time.monotonic()
    _, items = gather(runs, seed)
    by_hidden = {x["hidden_id"]: x for kind in items for x in items[kind]}
    known = {kind: {x["hidden_id"] for x in items[kind]} for kind in items}
    previous = [i.summary for i in earlier.fixes()] if earlier else []
    reply, warnings = ask(client, model, system_prompt(bool(previous)), user_prompt(items, len(runs), previous),
                          known, by_hidden, len(previous))

    order = list(runs)
    total = len(runs)

    def cites_of(ids):
        members = [by_hidden[i] for i in ids]
        models = [m for m in order if any(x["model"] == m for x in members)]
        cites = sorted((Cite(model=x["model"], finding_id=x["item_id"]) for x in members),
                       key=lambda c: (order.index(c.model), c.finding_id))
        quote = next((x["quote"] for x in members if x.get("quote")), None)
        return members, models, cites, quote

    still_open_ids = {i for p in reply.previous if p.status == "open" for i in p.finding_ids}
    issues = []
    for g in reply.groups:
        members, models, cites, quote = cites_of(g.finding_ids)
        section = "all" if len(models) == total else "some" if len(models) > 1 else "one"
        severity = min((x["severity"] for x in members), key=lambda s: SEVERITY_RANK.get(s, 9))
        issues.append(Issue(summary=g.summary, section=section, models=models, cites=cites, quote=quote,
                            severity=severity, carried=any(i in still_open_ids for i in g.finding_ids)))
    strengths = []
    for s in reply.strengths:
        _, models, cites, quote = cites_of(s.strength_ids)
        strengths.append(StrengthItem(summary=s.summary, models=models, cites=cites, quote=quote))
    strengths.sort(key=lambda s: -len(s.models))
    questions = []
    for q in reply.open_questions:
        asked = [i for i in q.source_ids if i in known["questions"]]
        cited = [i for i in q.source_ids if i in by_hidden]
        questions.append(Question(
            question=q.question, ask=q.ask, asked_by=max(1, len(asked)), cites=cites_of(cited)[2] if cited else [],
            sides=[Side(model=by_hidden[s.finding_id]["model"], finding_id=by_hidden[s.finding_id]["item_id"], says=s.says)
                   for s in q.sides]))
    questions.sort(key=lambda q: (not q.sides, -q.asked_by))
    progress = None
    if earlier:
        status = {p.id: p.status for p in reply.previous}
        progress = Progress(session_id=earlier.session_id,
                            landed=[t for i, t in enumerate(previous, 1) if status.get(f"P{i}") == "landed"],
                            still_open=[t for i, t in enumerate(previous, 1) if status.get(f"P{i}") == "open"])
    return Consolidation(
        run_ids=run_ids, judge_model=model, finding_count=len(items["findings"]), issues=issues, strengths=strengths,
        questions=questions, roast_line=reply.roast_line.strip(), next_move=reply.next_move,
        verdicts={m: runs[m].verdict_shown for m in order}, session_id=session_id, artifact_name=artifact_name,
        artifact_type=artifact_type, progress=progress, warnings=warnings,
        created=datetime.now(timezone.utc).isoformat(timespec="seconds"), seconds=round(time.monotonic() - started, 1),
    )


# --- Saved so reopening costs nothing ----------------------------------------------------

def _all(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def save(result: Consolidation, path: Path = DEFAULT_LOG) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(result.model_dump_json() + "\n")


def find(run_ids: dict[str, str], path: Path = DEFAULT_LOG) -> Consolidation | None:
    """The latest saved consolidation of exactly these runs."""
    match = None
    for data in _all(path):
        if data.get("run_ids") == run_ids:
            match = data
    return Consolidation.model_validate(match) if match else None


def earlier_version(session_id: str, artifact_name: str, artifact_type: str,
                    path: Path = DEFAULT_LOG) -> Consolidation | None:
    """The latest consolidation of an earlier text of the same spec and type, if any."""
    match = None
    for data in _all(path):
        if (data.get("artifact_name") == artifact_name and data.get("artifact_type") == artifact_type
                and data.get("session_id") and data.get("session_id") != session_id):
            match = data
    return Consolidation.model_validate(match) if match else None


# --- The checklist: which fixes you've ticked ----------------------------------------------

def ticked(key: str, path: Path = CHECKLIST) -> set[str]:
    try:
        return set(json.loads(path.read_text(encoding="utf-8")).get(key, []))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def set_ticked(key: str, summary: str, done: bool, path: Path = CHECKLIST) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    items = set(data.get(key, []))
    (items.add if done else items.discard)(summary)
    data[key] = sorted(items)
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
