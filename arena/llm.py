"""One small wrapper around any OpenAI-compatible endpoint.

Claude, GPT and Gemini are each reached through their maker's OpenAI-compatible
endpoint with your own key. OpenRouter is an optional fallback: one key for many models.
"""

import os
from typing import Protocol

from openai import OpenAI

DEFAULT_BASE_URL = "https://api.anthropic.com/v1/"
DEFAULT_MODEL = "claude-sonnet-5-5"


class ChatClient(Protocol):
    def complete(self, model: str, system: str, user: str) -> str: ...


OPENAI_URL = "https://api.openai.com/v1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
OPENROUTER_URL = "https://openrouter.ai/api/v1"

# Each maker's endpoint, the key it reads from .env, and how it limits answer length.
# OpenAI's newer models reject max_tokens and think before answering, so they get a bigger allowance.
PROVIDERS = {
    "anthropic": ("LLM_API_KEY", None, "max_tokens", 4000),
    "openai": ("OPENAI_API_KEY", OPENAI_URL, "max_completion_tokens", 16000),
    "google": ("GEMINI_API_KEY", GEMINI_URL, "max_tokens", 16000),
    "openrouter": ("OPENROUTER_API_KEY", OPENROUTER_URL, "max_tokens", 16000),
}


class OpenAICompatibleClient:
    def __init__(self, api_key: str, base_url: str, timeout: float = 120.0,
                 limit_param: str = "max_tokens", limit: int = 4000):
        self._client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)
        self._limit = {limit_param: limit}

    def complete(self, model: str, system: str, user: str) -> str:
        response = self._client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            **self._limit,
        )
        return (response.choices[0].message.content or "").strip()


def client_from_env() -> OpenAICompatibleClient:
    api_key = os.environ.get("LLM_API_KEY")
    if not api_key:
        raise RuntimeError("Set LLM_API_KEY in your .env file (see .env.example).")
    return OpenAICompatibleClient(api_key, os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL))


def provider_client(provider: str) -> OpenAICompatibleClient:
    """A client for OpenAI, Google (Gemini) or OpenRouter, using that provider's key from .env."""
    if provider == "anthropic":
        return client_from_env()
    key_name, base_url, limit_param, limit = PROVIDERS[provider]
    api_key = os.environ.get(key_name)
    if not api_key:
        raise RuntimeError(f"Set {key_name} in your .env file.")
    return OpenAICompatibleClient(api_key, base_url, limit_param=limit_param, limit=limit)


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
