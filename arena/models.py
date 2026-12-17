"""The models a user can pick, read from models.toml.

Each model is reached directly with its maker's key (Anthropic, OpenAI or Google). A model can
also name an OpenRouter fallback, used only when its direct key is missing and OPENROUTER_API_KEY is set.
"""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from . import llm

MODELS_FILE = Path(__file__).resolve().parent.parent / "models.toml"
OPENROUTER_URL = llm.OPENROUTER_URL
Provider = Literal["anthropic", "openai", "google"]
KEY_LABEL = {"anthropic": "Anthropic key", "openai": "OpenAI key", "google": "Gemini key"}


@dataclass(frozen=True)
class ModelChoice:
    id: str
    name: str
    provider: Provider
    model: str  # empty for Anthropic means "use LLM_MODEL"
    openrouter_model: str = ""  # optional fallback through OpenRouter

    @property
    def key_name(self) -> str:
        return llm.PROVIDERS[self.provider][0]

    @property
    def route(self) -> str | None:
        """'direct', 'openrouter' or None (no key yet)."""
        if os.environ.get(self.key_name):
            return "direct"
        if self.openrouter_model and os.environ.get("OPENROUTER_API_KEY"):
            return "openrouter"
        return None

    @property
    def model_id(self) -> str:
        if self.route == "openrouter":
            return self.openrouter_model
        return self.model or llm.model_from_env()

    @property
    def needs(self) -> str:
        """What to add to use this model, for labels: e.g. 'OpenAI key'."""
        return KEY_LABEL[self.provider]

    @property
    def via(self) -> str:
        """The key a roast will use, for the cost line: e.g. 'OpenAI key'."""
        return "OpenRouter key" if self.route == "openrouter" else KEY_LABEL[self.provider]

    def available(self) -> bool:
        return self.route is not None


def load_models(path: Path = MODELS_FILE) -> list[ModelChoice]:
    with path.open("rb") as f:
        entries = tomllib.load(f).get("model", [])
    models = [ModelChoice(e["id"], e["name"], e["provider"], e.get("model", ""), e.get("openrouter_model", ""))
              for e in entries]
    if not models:
        raise ValueError(f"{path} lists no models")
    if len({m.id for m in models}) != len(models):
        raise ValueError(f"{path} has a repeated model id")
    unknown = [m.provider for m in models if m.provider not in KEY_LABEL]
    if unknown:
        raise ValueError(f"{path} has an unknown provider: {unknown[0]} (use anthropic, openai or google)")
    return models


def client_for(choice: ModelChoice) -> llm.ChatClient:
    """Looked up through the llm module at call time, so tests can swap in fakes."""
    if choice.provider == "anthropic":
        return llm.client_from_env()
    return llm.provider_client("openrouter" if choice.route == "openrouter" else choice.provider)


def display_name(model_id: str, models: list[ModelChoice]) -> str:
    """Name for a logged model string, e.g. 'gpt-6.2-sol' or '~openai/gpt-sol-latest' -> 'GPT'."""
    for m in models:
        if model_id in {m.model_id, m.model, m.openrouter_model} - {""}:
            return m.name
    return llm.model_label(model_id)


FAMILY = {"anthropic": ("claude",), "openai": ("gpt", "openai/", "o1", "o3", "o4"), "google": ("gemini", "google/")}


def id_for(model_id: str, models: list[ModelChoice]) -> str | None:
    """Which model in the list produced a logged run, e.g. 'gpt-6.2-sol' -> 'gpt'.

    Exact names first; then by family, so runs made before a model was upgraded still match."""
    for m in models:
        if model_id in {m.model_id, m.model, m.openrouter_model} - {""}:
            return m.id
    name = model_id.lower().lstrip("~")
    for m in models:
        if any(name.startswith(prefix) for prefix in FAMILY[m.provider]):
            return m.id
    return None


def load_judge(models: list[ModelChoice], path: Path = MODELS_FILE) -> ModelChoice:
    """The model that consolidates findings: 'judge' in models.toml, else the first model."""
    with path.open("rb") as f:
        wanted = tomllib.load(f).get("judge", "")
    return next((m for m in models if m.id == wanted), models[0])
