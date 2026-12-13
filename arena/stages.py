"""The decision being evaluated depends on what is being reviewed."""

STAGE_QUESTIONS = {
    "Product idea": "Ready for discovery?",
    "Feature proposal": "Ready for prioritization?",
    "Feature specification": "Ready for engineering?",
    "Pricing change": "Ready for rollout?",
    "AI workflow": "Ready for controlled deployment?",
}

ARTIFACT_TYPES = tuple(STAGE_QUESTIONS)


def stage_question(artifact_type: str) -> str:
    if artifact_type not in STAGE_QUESTIONS:
        raise ValueError(f"Unknown artifact type '{artifact_type}'. Use one of: {', '.join(ARTIFACT_TYPES)}")
    return STAGE_QUESTIONS[artifact_type]
