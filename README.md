# Product Roast Arena

**Cross-functional review before engineering starts.**

Four AI critics roast your product idea so your customers don't have to, then a moderator weighs their views into one verdict.

Paste a product idea, feature spec, pricing change or AI workflow. Four critics review it independently: an Enterprise Buyer, a Security & Compliance reviewer, an On-Call Engineer and an End User. Then a moderator gives a stage-aware verdict (Proceed, Proceed with conditions, or Rework), names the biggest tension between the critics, and suggests the next move.

## Status

V1 is built: a Streamlit screen where four critics review the artifact, each with its own colour, icon and one-line gut reaction, then The Referee weighs their views into one verdict, checked by plain-code rules. Results open on a Verdict tab (colour-coded banner, top fixes and a scorecard per critic), with Critics and Report tabs beside it, and a live progress view shows each critic finishing. Every run is saved to runs.jsonl and can be downloaded as a Markdown report. A Deep mode toggle switches between a quick roast (one call plays all four critics) and a deep roast (four independent critics, then The Referee), and every run on the same text is listed for comparison. The spec and the prototypes that shaped it are in `docs/`.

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
python -m arena.cli --file examples/audit_log_export.md                       # quick roast
python -m arena.cli --file examples/audit_log_export.md --deep                # deep roast
python -m arena.cli --file examples/audit_log_export.md --deep --persona gatekeeper  # one critic
python -m arena.cli --file examples/audit_log_export.md --type "Product idea" --evidence "Just a hunch"
python -m pytest              # tests use a fake model, no API key needed
```

## Experiment: Panel vs Single prompt

**Question.** Do four independent critics plus a referee (5 calls) find more than one prompt that plays every role (1 call)?

**Setup.** The same spec (`examples/audit_log_export.md`), the same model (Claude Sonnet 5.5), one run in each mode. The spec has five problems planted in it. Full reports: [panel](docs/experiments/audit-log-export-panel.md), [single prompt](docs/experiments/audit-log-export-single.md).

| Planted problem | Panel | Single prompt |
| --- | --- | --- |
| Long-lived credentials pasted into a settings page | Found | Found |
| Personal data exported with no filtering | Found | Found |
| Failed exports retried silently, no alert | Found | Found |
| No defaults and no way to test the setup | Found | Found |
| Changes to the export settings not audit-logged | Partly | Found |
| **Score** | **4.5 / 5** | **5 / 5** |

| | Panel | Single prompt |
| --- | --- | --- |
| Verdict | Rework | Rework |
| Findings | 12 | 11 |
| The Skeptical Buyer | Major, 3 findings, linked security to adoption | Minor, 2 findings, softer |
| Issues raised by more than one critic | 3, one spanning business, engineering and security | 2 |

**What I saw.**

- On catching planted problems, the single prompt kept up, and caught the audit-logging gap more explicitly.
- The panel was more cross-functional. Each critic stayed sharp in its own lane, and the Buyer connected a security risk to adoption, which the single prompt missed. Its Referee also tied more lenses together.
- In one call, the weakest lens (business) got the least attention. That matches the risk the panel design was meant to address: roles blending in a single pass.

**Decision.** Quick by default, deep on demand. The single prompt caught the planted problems, so it is the fast default (a **quick roast**). The panel keeps each lens sharper, so it is one toggle away (**Deep mode**). One run on one spec is not proof, so the next step is 2 to 3 runs per mode on a few more specs, including a strong spec that should pass.

## Planned stack

Python, Streamlit, Pydantic, and an OpenAI-compatible client through OpenRouter.
