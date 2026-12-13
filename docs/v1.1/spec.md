# Product Roast Arena: V1.1 spec

**Second and third opinions.** Run the same roast on GPT and Gemini, see each model's review in its own tab, and see at a glance where the verdicts agree.

Status: draft. Everything not covered here works as in the [V1 spec](../v1/spec.md).

## Why

Different models catch different problems and can disagree on whether something is ready. A PM who checks one model's verdict against others gets a better-calibrated decision. Disagreement is the signal: it points to the question to settle first.

## Scope

| In V1.1 | Not in V1.1 |
| --- | --- |
| Second and third opinion buttons after a roast | Side-by-side comparison of findings (V1.2) |
| One tab per model, each with the existing Verdict, Critics and Report views | Matching findings across models |
| An agreement strip above the tabs | A different model per critic (Later) |
| One extra key for all extra models | A full model picker |

## How it works

1. The user roasts as today. Claude gives the first opinion.
2. Under the results, two buttons appear: **Second opinion: GPT** and **Third opinion: Gemini**. Each runs the same text, type, context and mode on that model.
3. Each opinion opens as a model pill at the top of the results: **Claude | GPT | Gemini**. Pills look different from the Verdict | Critics | Report tabs, so the two levels don't blur.
4. Above the pills, an **agreement strip** shows each model's verdict and a one-line summary, for example: "Claude: Rework · GPT: Proceed with conditions · Gemini: Rework. 2 of 3 say Rework."
5. If the models disagree, the strip says so plainly and names each model's biggest tension, so the user knows what to look at first.
6. A model that fails shows "Did not answer" in the strip and its tab; the others still show.

## Models and keys

- Extra opinions go through **OpenRouter**, so one extra key (`OPENROUTER_API_KEY`) covers both models. Claude stays on the Anthropic key.
- Two preset models: a current GPT model and a current Gemini model. Exact versions are chosen at build time and kept in `.env`, so they can change without code changes.
- Without the extra key, the buttons are disabled with a hint on how to add it.

## Cost and time

- Extra opinions follow the Deep mode toggle: a quick roast is 1 call per model, a deep roast is 5.
- Opinions run one at a time, when the user clicks. Nothing runs automatically.

## Data

- No new structures: each opinion is a normal run in `runs.jsonl`, in the same review session as the first.
- The run log already records the model per run, so the strip and later comparison read from it.
- The report gets one file per model; a combined report is V1.2.

## Acceptance criteria

- [ ] After a roast, both opinion buttons appear; with no OpenRouter key they are disabled with a hint.
- [ ] Each opinion appears as its own model pill with Verdict, Critics and Report.
- [ ] The agreement strip shows every model's verdict and counts agreement correctly.
- [ ] One model failing never hides the others.
- [ ] GPT and Gemini replies pass the same validation and rules as Claude's.
- [ ] Tests cover the strip, failures and the disabled state, using a fake client.

## Open questions

- [ ] Which exact GPT and Gemini versions?
- [ ] Should the strip also show how many findings each model raised per critic?
- [ ] Should "roast again" re-run every opinion, or only the first?

## Starting point

The V1 [second opinion prototype](../v1/prototypes/02-second-opinion/) explored this flow. V1.1 keeps its idea of a verdict strip above model tabs, without the finding grouping, which moves to V1.2.
