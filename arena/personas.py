"""Personas are config files in personas/, one per critic.

Adding a critic (or, later, a custom persona) means adding a file, not code.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

PERSONA_DIR = Path(__file__).resolve().parent.parent / "personas"
OTHER = "Other"


@dataclass(frozen=True, eq=False)
class Persona:
    id: str
    name: str
    role: str
    id_prefix: str
    core_question: str
    categories: tuple[str, ...]
    category_meanings: dict[str, str]
    prompt: str

    @property
    def allowed_categories(self) -> tuple[str, ...]:
        return (*self.categories, OTHER)


def load_persona(persona_id: str, directory: Path = PERSONA_DIR) -> Persona:
    path = directory / f"{persona_id}.toml"
    if not path.exists():
        known = ", ".join(sorted(p.stem for p in directory.glob("*.toml")))
        raise ValueError(f"No persona '{persona_id}'. Known personas: {known}")
    with path.open("rb") as f:
        data = tomllib.load(f)
    return Persona(
        id=persona_id,
        name=data["name"],
        role=data["role"],
        id_prefix=data["id_prefix"],
        core_question=data["core_question"],
        categories=tuple(data["categories"]),
        category_meanings=dict(data.get("category_meanings", {})),
        prompt=data["prompt"].strip(),
    )


def persona_title(persona_id: str) -> str:
    """The critic's name and role, for a critic that did not answer, e.g. "The 3 AM Engineer (Engineering)"."""
    try:
        p = load_persona(persona_id)
    except (OSError, ValueError):  # a critic that no longer exists, in an old run
        return persona_id
    return f"{p.name} ({p.role})"
