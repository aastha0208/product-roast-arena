"""Run the four critics at the same time. None sees another's review."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

from .critic import run_critic
from .llm import ChatClient
from .personas import load_persona
from .schemas import Context, CriticResult

PANEL = ("buyer", "engineer", "user", "gatekeeper")

Progress = Callable[[str, str], None]  # (who, state): state is "busy", "done" or "error"


def run_panel(
    client: ChatClient,
    model: str,
    artifact_text: str,
    artifact_type: str,
    persona_ids: tuple[str, ...] = PANEL,
    on_progress: Progress | None = None,
    context: Context | None = None,
) -> list[CriticResult]:
    """Results come back in panel order. One critic failing never stops the others.
    on_progress is called from this thread (never a worker) as each critic finishes."""
    personas = [load_persona(p) for p in persona_ids]
    with ThreadPoolExecutor(max_workers=len(personas)) as pool:
        futures = {pool.submit(run_critic, client, model, p, artifact_text, artifact_type, context): p.id for p in personas}
        results: dict[str, CriticResult] = {}
        for f in as_completed(futures):
            result = f.result()
            results[futures[f]] = result
            if on_progress:
                on_progress(futures[f], "done" if result.status == "ok" else "error")
    return [results[p.id] for p in personas]
