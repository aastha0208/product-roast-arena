"""Data shapes shared by every critic and every model.

The model returns ModelReview. The app turns it into CriticReview by adding
finding IDs and checking quotes, so every run has the same structure.
"""

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["Critical", "Major", "Minor", "No material concern"]
EvidenceClass = Literal["Explicit issue", "Missing information", "Potential risk"]


class ModelFinding(BaseModel):
    """One finding as the model writes it."""

    category: str
    evidence_class: EvidenceClass
    text: str = Field(min_length=1)
    quote: str | None = None


class ModelReview(BaseModel):
    """One critic's review as the model writes it."""

    severity: Severity
    headline: str = Field(min_length=1)
    findings: list[ModelFinding] = Field(default_factory=list, max_length=3)
    blocking_question: str | None = None


class Finding(BaseModel):
    """One finding after the app has checked it."""

    id: str
    category: str
    evidence_class: EvidenceClass
    text: str
    quote: str | None = None
    quote_not_found: bool = False


class CriticReview(BaseModel):
    """One critic's checked review."""

    persona_id: str
    persona_name: str
    role: str
    severity: Severity
    headline: str
    findings: list[Finding]
    blocking_question: str | None = None


class CriticResult(BaseModel):
    """What one critic call produced. A failure is a result, never an exception."""

    persona_id: str
    model: str
    status: Literal["ok", "error"]
    review: CriticReview | None = None
    error: str | None = None
    raw_outputs: list[str] = Field(default_factory=list)
    retries: int = 0
    latency_s: float = 0.0
