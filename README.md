# Product Roast Arena

**Cross-functional review before engineering starts.**

Four AI critics roast your product idea so your customers don't have to, then a moderator weighs their views into one verdict.

Paste a product idea, feature spec, pricing change or AI workflow. Four critics review it independently: an Enterprise Buyer, a Security & Compliance reviewer, an On-Call Engineer and an End User. Then a moderator gives a stage-aware verdict (Proceed, Proceed with conditions, or Rework), names the biggest tension between the critics, and suggests the next move.

## Status

Building V1. Steps 1–5 of 6 are done: a Streamlit screen where four critics review in parallel, then The Referee weighs their views into one verdict, checked by plain-code rules. Every run is saved to runs.jsonl and can be downloaded as a Markdown report. An experiment panel compares the panel with a single prompt on the same text. The spec and the prototypes that shaped it are in `docs/`.

## What's here

| Path | What it is |
| --- | --- |
| `docs/spec.md` | V1 spec: problem, scope, behaviour, decision rules, run log, edge cases, acceptance criteria, evaluation plan, technical plan |
| `docs/prototypes/01-review-screen/` | First prototype: review screen with mode and per-persona model settings |
| `docs/prototypes/02-second-opinion/` | Explores a "second opinion" flow: the same review on other models, compared |
| `docs/prototypes/03-v1-with-experiment/` | V1 direction: one simple user view, plus an experiment panel comparing Panel and Single prompt modes |

The prototypes are Claude Design canvases (`Main.dc.html` plus `canvas.json`). They run inside Claude Design, not as standalone web pages. Findings shown in them are illustrative sample data.

## How the design evolved

1. **Review screen.** Started with user-facing settings for mode and model per persona.
2. **Second opinion.** Explored running the same review on several models and grouping findings by agreement.
3. **V1.** Settled on no settings for users: one default model (Claude Sonnet 5.5), one button. Second opinions move to V1.1, and side-by-side comparison comes later. The data is structured from day one (finding IDs, fixed categories per persona, review sessions) so comparison can be added without rework.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env          # then put your Anthropic API key in .env
python -m streamlit run app.py                                                # the app in your browser
python -m arena.cli --file examples/audit_log_export.md                       # all four critics
python -m arena.cli --file examples/audit_log_export.md --persona gatekeeper  # one critic
python -m arena.cli --file examples/audit_log_export.md --type "Product idea" --evidence "Just a hunch"
python -m pytest              # tests use a fake model, no API key needed
```

## Planned stack

Python, Streamlit, Pydantic, and an OpenAI-compatible client through OpenRouter.
