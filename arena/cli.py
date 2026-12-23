"""Run a full review on one file and print it.

    python -m arena.cli --file examples/audit_log_export.md            # quick roast
    python -m arena.cli --file examples/audit_log_export.md --deep     # deep roast
    python -m arena.cli --file examples/audit_log_export.md --deep --persona gatekeeper
    python -m arena.cli --file examples/audit_log_export.md --evidence "Just a hunch" --fit Conflicts
    python -m arena.cli --file examples/audit_log_export.md --json
"""

import argparse
import sys
import time
import typing
from pathlib import Path

from dotenv import load_dotenv

from .llm import client_from_env, model_from_env
from .panel import PANEL
from .personas import load_persona
from .review import run_review
from .schemas import MAX_BACKGROUND, Context, CriticResult, Evidence, PriorityFit, ReviewRun
from .stages import ARTIFACT_TYPES


def print_critic(r: CriticResult) -> None:
    if r.status != "ok":
        print(f"== {r.persona_id}: FAILED ({r.error})\n")
        return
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


def print_readable(run: ReviewRun, seconds: float) -> None:
    print(f"\nDecision being evaluated: {run.decision_question}\n")
    ref = run.referee
    if ref and ref.status == "ok":
        v = ref.verdict
        override = f"  (The Referee said {v.verdict}; the rules changed it)" if run.rule_override else ""
        print(f"######## THE REFEREE: {run.verdict_shown.upper()}{override}")
        print(f"   Biggest tension: {v.biggest_tension}")
        print("   Top fixes:")
        for i, fix in enumerate(v.top_fixes, 1):
            print(f"     {i}. {fix}")
        print(f"   Next move: {v.next_move}")
        print(f"   Unanswered question: {v.unanswered_question}")
        if v.merged_issues:
            print("   Raised by more than one critic:")
            for m in v.merged_issues:
                print(f"     - {m.summary} ({', '.join(m.finding_ids)})")
    elif ref:
        print(f"######## THE REFEREE: FAILED ({ref.error}). No verdict; the critics' reviews follow.")
    else:
        print("######## No verdict: no critic answered.")
    for note in run.rule_notes:
        print(f"   Rule: {note}")
    print()
    for c in run.critics:
        print_critic(c)
    ok = sum(c.status == "ok" for c in run.critics)
    print(f"{ok} of {len(run.critics)} critics answered. Whole review took {seconds:.1f}s.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a Product Roast Arena review.")
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--type", default="Specification", help="one of: " + ", ".join(ARTIFACT_TYPES) + ", or your own")
    parser.add_argument("--evidence", choices=typing.get_args(Evidence))
    parser.add_argument("--fit", choices=typing.get_args(PriorityFit), help="fit with current priority")
    parser.add_argument("--background", help=f"anything the critics should know, up to {MAX_BACKGROUND} characters")
    parser.add_argument("--persona", default="all", help="'all' or one of: " + ", ".join(PANEL))
    parser.add_argument("--deep", action="store_true", help="deep roast: four critics independently, then The Referee")
    parser.add_argument("--json", action="store_true", help="print full JSON instead of a readable summary")
    args = parser.parse_args()
    if args.background and len(args.background.strip()) > MAX_BACKGROUND:
        parser.error(f"--background is over {MAX_BACKGROUND} characters")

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
    run = run_review(
        client,
        model_from_env(),
        args.file.read_text(encoding="utf-8"),
        args.type,
        Context(evidence=args.evidence, priority_fit=args.fit, background=args.background),
        persona_ids,
        "panel" if args.deep else "single",
    )
    seconds = time.monotonic() - started

    if args.json:
        print(run.model_dump_json(indent=2, exclude={"critics": {"__all__": {"raw_outputs"}}, "referee": {"raw_outputs"}}))
    else:
        print_readable(run, seconds)
    return 0 if run.verdict_shown else 1


if __name__ == "__main__":
    sys.exit(main())
