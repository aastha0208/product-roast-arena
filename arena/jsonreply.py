"""Shared handling for model replies that must be JSON in a set shape."""

import json
import re
from collections.abc import Callable
from typing import TypeVar

from .llm import ChatClient

T = TypeVar("T")


def extract_json(raw: str) -> dict:
    """Pull one JSON object out of a reply, tolerating code fences. Raises ValueError."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Reply contained no JSON object.")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"Reply was not valid JSON: {e}") from e


def call_with_retry(
    client: ChatClient,
    model: str,
    system: str,
    user: str,
    parse: Callable[[str], T],
    raw_outputs: list[str],
) -> tuple[T, int]:
    """Call once; if parse() raises ValueError, retry once with the error and use
    the retried reply. Returns (parsed, retries). Raises if the retry also fails."""
    raw = client.complete(model, system, user)
    raw_outputs.append(raw)
    try:
        return parse(raw), 0
    except ValueError as first_error:
        retry_user = f"{user}\n\nYour previous reply was rejected: {first_error}\nReply again with one valid JSON object only."
        raw = client.complete(model, system, retry_user)
        raw_outputs.append(raw)
        return parse(raw), 1
