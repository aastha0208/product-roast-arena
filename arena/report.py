"""Turn a review into a Markdown report people can paste into a doc, ticket or PR."""

from .personas import persona_title
from .schemas import QUOTE_NOT_FOUND, ReviewRun


MODE_LABEL = {"panel": "Deep roast (four critics reviewed independently, then The Referee: 5 calls)", "single": "Quick roast (one call plays all four critics and The Referee)"}


def to_markdown(run: ReviewRun, artifact_name: str, model: str, run_id: str | None = None) -> str:
    run_part = f" · **Run:** {run_id}" if run_id else ""
    lines = [
        f"# Product Roast Arena: {artifact_name}",
        "",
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
        lines += [f"**Verdict:** {run.verdict_shown}{note}", "", "## The Referee", "",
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
    lines += ["## The critics", ""]
    for c in run.critics:
        if c.status != "ok":
            lines += [f"### {persona_title(c.persona_id)}: did not answer", "", ""]
            continue
        r = c.review
        lines += [f"### {r.persona_name} · {r.role} · {r.severity}", ""]
        if r.roast_line:
            lines += [f"> *{r.roast_line}*", ""]
        lines += [r.headline, ""]
        for f in r.findings:
            lines.append(f"- **{f.id}** · {f.category} · {f.evidence_class}: {f.text}")
            if f.quote and not f.quote_not_found:
                lines.append(f'  - Evidence: "{f.quote}"')
            elif f.quote_not_found:
                lines.append(f"  - {QUOTE_NOT_FOUND}")
        if r.blocking_question:
            lines += ["", f"**Must answer:** {r.blocking_question}"]
        lines.append("")
    lines += ["---", f"Reviewed by {model}. Findings are AI-generated; check them before acting."]
    return "\n".join(lines)
