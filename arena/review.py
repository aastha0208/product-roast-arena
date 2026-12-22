"""One full review in either mode, then the rules.

panel:  four critics in parallel, then The Referee (5 calls). The deep roast.
single: one call writes all four reviews and the verdict (the default quick roast).
"""

from typing import Literal

from .llm import ChatClient
from .panel import PANEL, Progress, run_panel
from .personas import load_persona
from .referee import run_referee
from .rules import allowed_verdicts, apply_rules
from .schemas import Context, ReviewRun
from .single import run_single
from .stages import stage_question


def run_review(
    client: ChatClient,
    model: str,
    artifact_text: str,
    artifact_type: str,
    context: Context | None = None,
    persona_ids: tuple[str, ...] = PANEL,
    mode: Literal["panel", "single"] = "panel",
    on_progress: Progress | None = None,
) -> ReviewRun:
    """on_progress(who, state) reports live progress; who is a persona id or "referee"."""
    report = on_progress or (lambda who, state: None)
    context = context or Context()
    question = stage_question(artifact_type)

    if mode == "single":
        personas = [load_persona(p) for p in persona_ids]
        critics, referee = run_single(client, model, personas, artifact_text, artifact_type, context)
        for c in critics:
            report(c.persona_id, "done" if c.status == "ok" else "error")
        report("referee", "done" if referee.status == "ok" else "error")
    else:
        critics = run_panel(client, model, artifact_text, artifact_type, persona_ids, on_progress=report, context=context)
        referee = None

    allowed, notes = allowed_verdicts(critics, artifact_type, context)
    run = ReviewRun(mode=mode, artifact_type=artifact_type, decision_question=question, context=context,
                    critics=critics, allowed_verdicts=allowed, rule_notes=notes)

    if mode == "panel" and any(c.status == "ok" for c in critics):
        report("referee", "busy")
        referee = run_referee(client, model, critics, artifact_text, artifact_type, question, context, allowed)
        report("referee", "done" if referee.status == "ok" else "error")
    run.referee = referee
    if referee and referee.status == "ok":
        run.verdict_shown, run.rule_override = apply_rules(referee.verdict.verdict, allowed)
    return run
