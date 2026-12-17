# Product Roast Arena: V1.1 spec

**More opinions.** Roast the same text with other models (GPT and Gemini at launch), see each model's review in its own tab, and see at a glance where the verdicts agree.

Status: ready to build. Everything not covered here works as in the [V1 spec](../v1/spec.md).

## Why

Different models catch different problems and can disagree on whether something is ready. A PM who checks one model's verdict against others gets a better-calibrated decision. Disagreement is the signal: it points to the question to settle first.

## Scope

| In V1.1 | Not in V1.1 |
| --- | --- |
| A Model dropdown in the input row (Claude, GPT, Gemini) | Side-by-side comparison of findings (V1.2) |
| One tab (model pill) per model, each with the existing Verdict, Critics and Report views | Matching findings across models |
| An agreement strip with a "Where they split" note | A different model per critic (Later) |
| One extra key (OpenRouter) for all non-Claude models | Open models such as Llama and Mistral (after testing) |

## How it works

The input row reads, left to right: **[button] · Deep mode · Model [▾]**, with a cost line underneath.

1. The user roasts as today. The Model dropdown starts on Claude.
2. **The button label says what will happen:**
   - **Roast it**: no results yet.
   - **Get GPT's opinion**: the text is unchanged and the picked model has not answered yet. Adds an opinion.
   - **Roast it again**: the picked model already answered (re-runs it and replaces its result), or the text was edited.
   - **Roasting with GPT…**: while it runs.
3. **The Model list puts unasked models first and ticks answered ones**, for example "GPT, Gemini, ✓ Claude". The dropdown keeps the last model used.
4. **The cost line** shows the model, mode, calls and time, for example "GPT · quick roast · 1 call · about 10 seconds · uses your OpenRouter key". If the model already answered, it adds "replaces GPT's current result".
5. **A hint** appears after a roast, while the dropdown still shows an answered model and unasked models remain: "Want another opinion? Pick another model in the list to compare."
6. **While a model runs**, its strip card says "Roasting…", a dashed pill appears, and the progress panel shows each critic. Clicking another pill shows that model's results meanwhile.
7. **Each opinion opens as a model pill**: Claude | GPT | Gemini. Pills look different from the Verdict | Critics | Report tabs.
8. **The agreement strip** shows each model's verdict and a one-line gist, with a summary: "Only one opinion so far", "Split: Rework vs Proceed with conditions" (a tie), or "2 of 3 say Rework".
9. **"Where they split"** appears when verdicts differ. It names which models said what, then the core disagreement drawn from their biggest tensions.
10. **Editing the text** shows a note: "You changed the text. The opinions below were for the previous text. They're still in your run history." Old opinions fade. The next click starts fresh with the new text.
11. A model that fails shows "Did not answer" in the strip and its tab; the others still show.

## Models and keys

- **At launch: Claude, GPT and Gemini.** Llama and Mistral come later, once they handle the JSON format reliably.
- Claude stays on the Anthropic key. GPT and Gemini go through **OpenRouter**, so one extra key (`OPENROUTER_API_KEY`) covers both.
- Models are listed in a config file: display name, provider and model ID. Defaults use OpenRouter's "latest" aliases (`~openai/gpt-sol-latest`, `~google/gemini-pro-latest`), so they stay current without code changes.
- Without the OpenRouter key, GPT and Gemini show "(needs OpenRouter key)" in the list and the button is disabled with a hint on how to add it.

## Cost and time

- Extra opinions follow the Deep mode toggle: a quick roast is 1 call per model, a deep roast is 5.
- Opinions run one at a time, when the user clicks. Nothing runs automatically.

## Data

- No new structures: each opinion is a normal run in `runs.jsonl`, in the same review session as the first (same text).
- Re-running a model shows the newest result; both runs stay in the log.
- The "Your runs on this text" table gains a **Model** column.
- The Report tab downloads one file per model; a combined report is V1.2.

## Acceptance criteria

- [ ] The Model dropdown lists unasked models first and ticks answered ones.
- [ ] The button label matches the four cases above.
- [ ] A new model adds a pill; the same model replaces its result; edited text starts fresh with a note.
- [ ] The agreement strip shows every model's verdict, handles ties, and counts agreement correctly.
- [ ] One model failing never hides the others.
- [ ] Without an OpenRouter key, GPT and Gemini are marked and the button is disabled with a hint.
- [ ] GPT and Gemini replies pass the same validation and rules as Claude's.
- [ ] Tests cover all of the above with fake models.

## Open questions

- [ ] Should the strip also show how many findings each model raised per critic?
- [ ] When do Llama and Mistral join the list, and what reliability bar must they meet?

## Prototype

[`prototypes/01-second-and-third-opinion/`](prototypes/01-second-and-third-opinion/): the clickable flow and a six-step user journey.
