"""One full review: four critics in parallel, then The Referee, then the rules."""

from .llm import ChatClient
from .panel import PANEL, run_panel
from .referee import run_referee
from .rules import allowed_verdicts, apply_rules
from .schemas import Context, ReviewRun
from .stages import stage_question


def run_review(
    client: ChatClient,
    model: str,
    artifact_text: str,
    artifact_type: str,
    context: Context | None = None,
    persona_ids: tuple[str, ...] = PANEL,
) -> ReviewRun:
    context = context or Context()
    question = stage_question(artifact_type)
    critics = run_panel(client, model, artifact_text, artifact_type, persona_ids)
    allowed, notes = allowed_verdicts(critics, artifact_type, context)
    run = ReviewRun(
        artifact_type=artifact_type,
        decision_question=question,
        context=context,
        critics=critics,
        allowed_verdicts=allowed,
        rule_notes=notes,
    )
    if not any(c.status == "ok" for c in critics):
        return run  # nothing to referee
    run.referee = run_referee(client, model, critics, artifact_text, artifact_type, question, context, allowed)
    if run.referee.status == "ok":
        run.verdict_shown, run.rule_override = apply_rules(run.referee.verdict.verdict, allowed)
    return run
