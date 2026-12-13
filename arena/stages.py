"""The decision being evaluated depends on how far along the thing is."""

STAGE_QUESTIONS = {
    "Idea": "Ready for discovery?",
    "Proposal": "Ready for prioritization?",
    "Specification": "Ready for engineering?",
    "Pricing change": "Ready for rollout?",
    "AI workflow": "Ready for controlled deployment?",
}

ARTIFACT_TYPES = tuple(STAGE_QUESTIONS)
DEFAULT_QUESTION = "Ready for the next step?"

# Names used before the rename, so old runs and scripts still work.
LEGACY_TYPES = {
    "Product idea": "Idea",
    "Feature proposal": "Proposal",
    "Feature specification": "Specification",
}

TYPE_HELP = (
    "Idea: an early product or feature idea.\n\n"
    "Proposal: shaped, with a why and a rough scope.\n\n"
    "Specification: detailed enough to build."
)


def normalise_type(artifact_type: str) -> str:
    return LEGACY_TYPES.get(artifact_type, artifact_type)


def stage_question(artifact_type: str) -> str:
    """Built-in types have their own question; custom types get a neutral default."""
    return STAGE_QUESTIONS.get(normalise_type(artifact_type), DEFAULT_QUESTION)
