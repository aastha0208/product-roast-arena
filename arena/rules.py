"""Verdict rules in plain code. The Referee chooses; these rules decide what it may choose."""

from .personas import persona_title
from .schemas import VERDICT_ORDER, Context, CriticResult, Verdict
from .stages import normalise_type


def allowed_verdicts(critics: list[CriticResult], artifact_type: str, context: Context) -> tuple[list[Verdict], list[str]]:
    """Return (allowed verdicts in order, a note for each rule that applied)."""
    blocked: set[Verdict] = set()
    notes: list[str] = []
    ok = [c for c in critics if c.status == "ok"]
    severities = [c.review.severity for c in ok]

    if "Critical" in severities:
        blocked.add("Proceed")
        notes.append("A critic found a Critical issue, so Proceed is not allowed.")
    if len(ok) < len(critics):
        blocked.add("Proceed")
        missing = [persona_title(c.persona_id) for c in critics if c.status != "ok"]
        who = ", ".join(missing) if ok else "The critics"
        notes.append(f"{who} did not answer, so Proceed is not allowed.")
    if normalise_type(artifact_type) == "Idea" and context.evidence == "Just a hunch":
        blocked.add("Proceed")
        notes.append("The idea rests on a hunch, so Proceed is not allowed until it is validated.")
    if context.priority_fit == "Conflicts":
        blocked.add("Proceed")
        notes.append("It conflicts with the current priority, so Proceed is not allowed.")
    if ok and len(ok) == len(critics) and all(s in ("Minor", "No material concern") for s in severities):
        blocked.add("Rework")
        notes.append("Every critic found at most Minor issues, so Rework is not allowed.")

    return [v for v in VERDICT_ORDER if v not in blocked], notes


def apply_rules(model_verdict: Verdict, allowed: list[Verdict]) -> tuple[Verdict, bool]:
    """Keep the model's verdict if allowed; otherwise move to the nearest allowed one.
    Returns (verdict shown, whether it was overridden)."""
    if model_verdict in allowed:
        return model_verdict, False
    position = VERDICT_ORDER.index(model_verdict)
    nearest = min(allowed, key=lambda v: abs(VERDICT_ORDER.index(v) - position))
    return nearest, True
