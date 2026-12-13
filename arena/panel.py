"""Run the four critics at the same time. None sees another's review."""

from concurrent.futures import ThreadPoolExecutor

from .critic import run_critic
from .llm import ChatClient
from .personas import load_persona
from .schemas import CriticResult

PANEL = ("buyer", "engineer", "user", "gatekeeper")


def run_panel(
    client: ChatClient,
    model: str,
    artifact_text: str,
    artifact_type: str,
    persona_ids: tuple[str, ...] = PANEL,
) -> list[CriticResult]:
    """Results come back in panel order. One critic failing never stops the others."""
    personas = [load_persona(p) for p in persona_ids]
    with ThreadPoolExecutor(max_workers=len(personas)) as pool:
        futures = [pool.submit(run_critic, client, model, p, artifact_text, artifact_type) for p in personas]
        return [f.result() for f in futures]
