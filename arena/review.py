"""One full review in either mode, then the rules.

panel:  four critics in parallel, then The Referee (5 calls). What users get.
single: one call writes all four reviews and the verdict. For the experiment only.
"""

from typing import Literal

from .llm import ChatClient
from .panel import PANEL, run_panel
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
) -> ReviewRun:
    context = context or Context()
    question = stage_question(artifact_type)

    if mode == "single":
        personas = [load_persona(p) for p in persona_ids]
        critics, referee = run_single(client, model, personas, artifact_text, artifact_type, context)
    else:
        critics, referee = run_panel(client, model, artifact_text, artifact_type, persona_ids), None

    allowed, notes = allowed_verdicts(critics, artifact_type, context)
    run = ReviewRun(mode=mode, artifact_type=artifact_type, decision_question=question, context=context,
                    critics=critics, allowed_verdicts=allowed, rule_notes=notes)

    if mode == "panel" and any(c.status == "ok" for c in critics):
        referee = run_referee(client, model, critics, artifact_text, artifact_type, question, context, allowed)
    run.referee = referee
    if referee and referee.status == "ok":
        run.verdict_shown, run.rule_override = apply_rules(referee.verdict.verdict, allowed)
    return run
