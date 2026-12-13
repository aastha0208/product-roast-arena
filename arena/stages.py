"""The decision being evaluated depends on what is being reviewed."""

STAGE_QUESTIONS = {
    "Product idea": "Ready for discovery?",
    "Feature proposal": "Ready for prioritization?",
    "Feature specification": "Ready for engineering?",
    "Pricing change": "Ready for rollout?",
    "AI workflow": "Ready for controlled deployment?",
}

ARTIFACT_TYPES = tuple(STAGE_QUESTIONS)
DEFAULT_QUESTION = "Ready for the next step?"


def stage_question(artifact_type: str) -> str:
    """Built-in types have their own question; custom types get a neutral default."""
    return STAGE_QUESTIONS.get(artifact_type, DEFAULT_QUESTION)
