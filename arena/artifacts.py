"""Helpers for what is being reviewed: its display name and the user's own types."""

import json
import re
from pathlib import Path

from .stages import ARTIFACT_TYPES, LEGACY_TYPES

CUSTOM_TYPES_FILE = Path("custom_types.json")


def derive_name(text: str, fallback: str) -> str:
    """Use the first heading, else the first non-empty line, as the artifact's name."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    heading = next((line for line in lines if line.startswith("#")), None)
    name = re.sub(r"^#+\s*", "", heading or (lines[0] if lines else "")).strip()
    if not name:
        return fallback
    return name if len(name) <= 60 else name[:57].rstrip() + "..."


def load_custom_types(path: Path = CUSTOM_TYPES_FILE) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [t for t in data if isinstance(t, str)]
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_custom_type(name: str, path: Path = CUSTOM_TYPES_FILE) -> str | None:
    """Save a new type. Returns the cleaned name, or None if it is empty or already exists."""
    name = " ".join(name.split())[:40]
    existing = [t.lower() for t in (*ARTIFACT_TYPES, *LEGACY_TYPES, *load_custom_types(path))]
    if not name or name.lower() in existing:
        return None
    path.write_text(json.dumps([*load_custom_types(path), name], indent=2), encoding="utf-8")
    return name
