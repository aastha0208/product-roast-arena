"""Run the critics on one file and print their reviews.

    python -m arena.cli --file examples/audit_log_export.md
    python -m arena.cli --file examples/audit_log_export.md --persona gatekeeper
    python -m arena.cli --file examples/audit_log_export.md --json
"""

import argparse
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from .llm import client_from_env, model_from_env
from .panel import PANEL, run_panel
from .personas import load_persona
from .schemas import CriticResult
from .stages import ARTIFACT_TYPES, stage_question


def print_readable(results: list[CriticResult], artifact_type: str, seconds: float) -> None:
    print(f"\nDecision being evaluated: {stage_question(artifact_type)}\n")
    for r in results:
        if r.status != "ok":
            print(f"== {r.persona_id}: FAILED ({r.error})\n")
            continue
        rv = r.review
        retry = f", {r.retries} retry" if r.retries else ""
        print(f"== {rv.persona_name} · {rv.role}  [{rv.severity}]  ({r.latency_s}s{retry})")
        print(f"   {rv.headline}")
        for f in rv.findings:
            flag = "  (quote not found)" if f.quote_not_found else ""
            print(f"   {f.id}  {f.category} · {f.evidence_class}{flag}")
            print(f"        {f.text}")
            if f.quote and not f.quote_not_found:
                print(f'        Evidence: "{f.quote}"')
        if rv.blocking_question:
            print(f"   Must answer: {rv.blocking_question}")
        print()
    ok = sum(r.status == "ok" for r in results)
    print(f"{ok} of {len(results)} critics answered in {seconds:.1f}s total.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Product Roast Arena critics.")
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--type", default="Feature specification", choices=ARTIFACT_TYPES)
    parser.add_argument("--persona", default="all", help="'all' or one of: " + ", ".join(PANEL))
    parser.add_argument("--json", action="store_true", help="print full JSON instead of a readable summary")
    args = parser.parse_args()

    load_dotenv()
    persona_ids = PANEL if args.persona == "all" else (args.persona,)
    try:
        for p in persona_ids:
            load_persona(p)
        client = client_from_env()
    except (RuntimeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    started = time.monotonic()
    results = run_panel(client, model_from_env(), args.file.read_text(encoding="utf-8"), args.type, persona_ids)
    seconds = time.monotonic() - started

    if args.json:
        print(json.dumps([r.model_dump(exclude={"raw_outputs"}) for r in results], indent=2))
    else:
        print_readable(results, args.type, seconds)
    return 0 if all(r.status == "ok" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
