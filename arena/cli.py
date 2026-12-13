"""Step 1 check: run one critic on one file and print the result.

    python -m arena.cli --persona gatekeeper --type "Feature specification" --file examples/audit_log_export.md
"""

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from .critic import run_critic
from .llm import client_from_env, model_from_env
from .personas import load_persona
from .stages import ARTIFACT_TYPES


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one Product Roast Arena critic.")
    parser.add_argument("--persona", default="gatekeeper")
    parser.add_argument("--type", default="Feature specification", choices=ARTIFACT_TYPES)
    parser.add_argument("--file", required=True, type=Path)
    args = parser.parse_args()

    load_dotenv()
    try:
        persona = load_persona(args.persona)
        client = client_from_env()
    except (RuntimeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    result = run_critic(client, model_from_env(), persona, args.file.read_text(encoding="utf-8"), args.type)
    print(result.model_dump_json(indent=2, exclude={"raw_outputs"}))
    return 0 if result.status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
