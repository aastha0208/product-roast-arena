"""The models a user can pick, read from models.toml.

Claude talks to Anthropic directly. Every other model goes through OpenRouter,
so one extra key (OPENROUTER_API_KEY) covers them all.
"""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from . import llm

MODELS_FILE = Path(__file__).resolve().parent.parent / "models.toml"
OPENROUTER_URL = "https://openrouter.ai/api/v1"
Provider = Literal["anthropic", "openrouter"]


@dataclass(frozen=True)
class ModelChoice:
    id: str
    name: str
    provider: Provider
    model: str  # empty for Anthropic means "use LLM_MODEL"

    @property
    def model_id(self) -> str:
        return self.model or llm.model_from_env()

    @property
    def key_name(self) -> str:
        return "LLM_API_KEY" if self.provider == "anthropic" else "OPENROUTER_API_KEY"

    def available(self) -> bool:
        return bool(os.environ.get(self.key_name))


def load_models(path: Path = MODELS_FILE) -> list[ModelChoice]:
    with path.open("rb") as f:
        entries = tomllib.load(f).get("model", [])
    models = [ModelChoice(e["id"], e["name"], e["provider"], e.get("model", "")) for e in entries]
    if not models:
        raise ValueError(f"{path} lists no models")
    if len({m.id for m in models}) != len(models):
        raise ValueError(f"{path} has a repeated model id")
    return models


def client_for(choice: ModelChoice) -> llm.ChatClient:
    """Looked up through the llm module at call time, so tests can swap in fakes."""
    if choice.provider == "anthropic":
        return llm.client_from_env()
    return llm.openrouter_client()


def display_name(model_id: str, models: list[ModelChoice]) -> str:
    """Name for a logged model string, e.g. '~openai/gpt-sol-latest' -> 'GPT'."""
    for m in models:
        if m.model_id == model_id:
            return m.name
    return llm.model_label(model_id)
