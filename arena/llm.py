"""One small wrapper around any OpenAI-compatible endpoint.

Claude is reached through Anthropic's OpenAI-compatible endpoint; GPT, Gemini
and any other model in models.toml go through OpenRouter.
"""

import os
from typing import Protocol

from openai import OpenAI

DEFAULT_BASE_URL = "https://api.anthropic.com/v1/"
DEFAULT_MODEL = "claude-sonnet-5-5"


class ChatClient(Protocol):
    def complete(self, model: str, system: str, user: str) -> str: ...


class OpenAICompatibleClient:
    def __init__(self, api_key: str, base_url: str, timeout: float = 120.0):
        self._client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

    def complete(self, model: str, system: str, user: str) -> str:
        response = self._client.chat.completions.create(
            model=model,
            max_tokens=4000,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        )
        return (response.choices[0].message.content or "").strip()


def client_from_env() -> OpenAICompatibleClient:
    api_key = os.environ.get("LLM_API_KEY")
    if not api_key:
        raise RuntimeError("Set LLM_API_KEY in your .env file (see .env.example).")
    return OpenAICompatibleClient(api_key, os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL))


def openrouter_client() -> OpenAICompatibleClient:
    """For every non-Claude model (GPT, Gemini and others listed in models.toml)."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENROUTER_API_KEY in your .env file to ask GPT or Gemini.")
    return OpenAICompatibleClient(api_key, "https://openrouter.ai/api/v1")


def model_from_env() -> str:
    return os.environ.get("LLM_MODEL", DEFAULT_MODEL)


def model_label(model: str) -> str:
    """A readable name for display, e.g. claude-sonnet-5-5 -> Claude Sonnet 5.5."""
    name = model.split("/")[-1]
    parts = name.split("-")
    words, version = [], []
    for part in parts:
        (version if part.isdigit() else words).append(part)
    acronyms = {"gpt": "GPT", "ai": "AI"}
    label = " ".join(acronyms.get(w, w.capitalize() if w.islower() else w) for w in words)
    return f"{label} {'.'.join(version)}".strip()
