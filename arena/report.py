"""Turn a review into a Markdown report people can paste into a doc, ticket or PR."""

import re

from .consolidate import Cite, Consolidation, question_id
from .personas import persona_title
from .schemas import QUOTE_NOT_FOUND, ReviewRun


MODE_LABEL = {"panel": "Deep roast (four critics reviewed independently, then The Referee: 5 calls)", "single": "Quick roast (one call plays all four critics and The Referee)"}


def to_markdown(run: ReviewRun, artifact_name: str, model: str, run_id: str | None = None) -> str:
    """One model's report."""
    lines = [f"# Product Roast Arena: {artifact_name}", ""] + review_lines(run, run_id)
    lines += ["---", f"Reviewed by {model}. Findings are AI-generated; check them before acting."]
    return "\n".join(lines)


def review_lines(run: ReviewRun, run_id: str | None = None, level: int = 2) -> list[str]:
    """One model's review without a title or footer. `level` is the depth of its headings."""
    h = "#" * level
    run_part = f" · **Run:** {run_id}" if run_id else ""
    lines = [
        f"**Mode:** {MODE_LABEL[run.mode]}{run_part}  ",
        f"**Decision:** {run.decision_question}  ",
    ]
    if run.context.evidence:
        lines.append(f"**Why it's needed:** {run.context.evidence}  ")
    if run.context.priority_fit:
        lines.append(f"**Fit with current priority:** {run.context.priority_fit}  ")
    if run.context.background:
        lines += ["", "**Background given to the critics**", ""]
        lines += [f"> {line}".rstrip() for line in run.context.background.splitlines()] + [""]
    ref = run.referee
    if ref and ref.status == "ok":
        v = ref.verdict
        note = f" (The Referee said {v.verdict}; the rules changed it)" if run.rule_override else ""
        lines += [f"**Verdict:** {run.verdict_shown}{note}", "", f"{h} The Referee", "",
                  f"**Biggest tension.** {v.biggest_tension}", "", "**Top fixes**", ""]
        lines += [f"{i}. {fix}" for i, fix in enumerate(v.top_fixes, 1)]
        lines += ["", f"**Next move.** {v.next_move}", "", f"**Unanswered question.** {v.unanswered_question}", ""]
        if v.merged_issues:
            lines += ["**Raised by more than one critic**", ""]
            lines += [f"- {m.summary} ({', '.join(m.finding_ids)})" for m in v.merged_issues]
            lines.append("")
    else:
        lines += ["**Verdict:** none (The Referee did not answer)", ""]
    if run.rule_notes:
        lines += ["**Rules applied**", ""] + [f"- {n}" for n in run.rule_notes] + [""]
    lines += [f"{h} The critics", ""]
    for c in run.critics:
        if c.status != "ok":
            lines += [f"{h}# {persona_title(c.persona_id)}: did not answer", "", ""]
            continue
        r = c.review
        lines += [f"{h}# {r.persona_name} · {r.role} · {r.severity}", ""]
        if r.roast_line:
            lines += [f"> *{r.roast_line}*", ""]
        lines += [r.headline, ""]
        for s in r.strengths:
            lines.append(f"- **{s.id}** · Strength: {s.text}")
            if s.quote and not s.quote_not_found:
                lines.append(f'  - Evidence: "{s.quote}"')
        for f in r.findings:
            lines.append(f"- **{f.id}** · {f.category} · {f.evidence_class}: {f.text}")
            if f.quote and not f.quote_not_found:
                lines.append(f'  - Evidence: "{f.quote}"')
            elif f.quote_not_found:
                lines.append(f"  - {QUOTE_NOT_FOUND}")
        if r.blocking_question:
            lines += ["", f"**Must answer ({question_id(r)}):** {r.blocking_question}"]
        lines.append("")
    return lines


def combined_filename(artifact_name: str, version: int | None = None) -> str:
    slug = re.sub(r"[^\w]+", "-", artifact_name.lower()).strip("-_")[:60].strip("-_") or "your-text"
    return f"roast-combined-{slug}{f'-v{version}' if version else ''}.md"


def combined_markdown(c: Consolidation, runs: dict[str, ReviewRun], names: dict[str, str], ticked: set[str],
                      version: int | None = None, earlier_version: int | None = None, judge: str = "") -> str:
    """The consolidated view, then every model's full review, in one report.

    `runs` and `names` are keyed by model id. `ticked` holds the summaries of the fixes already ticked."""
    total = len(c.run_ids)

    def name(mid: str) -> str:
        return names.get(mid, mid)

    def sources(quote: str | None, cites: list[Cite]) -> list[str]:
        lines = [f'  - Evidence: "{quote}"'] if quote else []
        return lines + ([f"  - Sources: {' · '.join(f'{name(x.model)} {x.finding_id}' for x in cites)}"] if cites else [])

    lines = [f"# Combined roast: {c.artifact_name or 'your text'}", ""]
    if c.roast_line:
        lines += [f"> *{c.roast_line}*", ""]
    verdicts = " · ".join(f"{name(m)}: {c.verdicts.get(m) or 'none'}" for m in c.run_ids)
    run_list = " · ".join(f"{name(m)} {r}" for m, r in c.run_ids.items())
    lines += [f"**Bottom line:** {c.bottom_line()}  ", f"**Verdicts:** {verdicts}  ", f"**Runs:** {run_list}"
              + (f" · **Version:** V{version}" if version else ""), ""]
    if c.progress:
        landed, still = len(c.progress.landed), len(c.progress.still_open)
        new = sum(1 for i in c.issues if not i.carried)
        since = f"V{earlier_version}" if earlier_version else "the earlier version"
        lines += [f"**Since {since}:** {landed} of {landed + still} fixes landed · {still} still open · {new} new", ""]
    lines += [f"> Note: {w}" for w in c.warnings] + ([""] if c.warnings else [])

    if good := c.agreed_strengths():
        lines += ["## What's working", ""]
        for s in good:
            lines += [f"- {s.summary} ({len(s.models)} of {total})"] + sources(s.quote, s.cites)
        lines.append("")
    if fixes := c.fixes():
        lines += ["## What to fix", ""]
        for i in fixes:
            who = f"{len(i.models)} of {total}" if i.section != "one" else f"{name(i.models[0])} only"
            state = (", still open" if i.carried else ", new") if c.progress else ""
            lines += [f"- [{'x' if i.summary in ticked else ' '}] {i.summary} ({who}{state})"] + sources(i.quote, i.cites)
        lines.append("")
    if c.questions:
        lines += ["## Open questions", ""]
        for q in c.questions:
            lines.append(f"- **{q.question}**" + (f" → {q.ask}" if q.ask else ""))
            lines += [f"  - {name(x.model)} ({x.finding_id}): {x.says}" for x in q.sides] or sources(None, q.cites)
        lines.append("")
    lines += ["## Next move", "", c.next_move, ""]
    for mid, run in runs.items():
        lines += [f"## Full review: {name(mid)}", ""] + review_lines(run, c.run_ids.get(mid), level=3)
    by = f" by {judge}" if judge else ""
    lines += ["---", f"Consolidated{by}. Findings are AI-generated; check them before acting."]
    return "\n".join(lines)
