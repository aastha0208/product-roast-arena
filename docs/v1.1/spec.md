# Product Roast Arena: V1.1 spec

**More opinions.** Roast the same text with other models (GPT and Gemini at launch), see each model's review in its own tab, and see at a glance where the verdicts agree. Then consolidate everything the models found into one short page, keep a history of every roast, and track which fixes landed in the next version.

Status: built, with tests. Testing with real models. Everything not covered here works as in the [V1 spec](../v1/spec.md).

## Why

Different models catch different problems and can disagree on whether something is ready. A PM who checks one model's verdict against others gets a better-calibrated decision. Disagreement is the signal: it points to the question to settle first.

## Scope

| In V1.1 | Not in V1.1 |
| --- | --- |
| A Model dropdown in the input row (Claude, GPT, Gemini) | A combined report download (V1.2) |
| One tab (model pill) per model, each with the existing Verdict, Critics and Report views | A different model per critic (Later) |
| An agreement strip with a "Where they split" note | Open models such as Llama and Mistral (after testing) |
| Each model on its maker's key (Anthropic, OpenAI, Google), with OpenRouter as an optional fallback | Comparing different specs or types with each other |
| **Run history:** All runs, opening and comparing past runs (now the **All Roasts** side panel) | |
| **Get another opinion** on a past run (now **Load this text**) | |
| **Consolidate findings** across models, with a checklist that follows the spec | |
| Critics name up to two strengths per roast | |

## How it works

The input row reads, left to right: **[button] · Deep mode · Model [▾]**, with a cost line underneath.

1. The user roasts as today. The Model dropdown starts on Claude.
2. **The button label says what will happen:**
   - **Roast it**: no results yet.
   - **Get GPT's opinion**: the text is unchanged and the picked model has not answered yet. Adds an opinion.
   - **Roast it again**: the picked model already answered (re-runs it and replaces its result), or the text was edited.
   - **Roasting with GPT…**: while it runs.
3. **The Model list puts unasked models first and ticks answered ones**, for example "GPT, Gemini, ✓ Claude". The dropdown keeps the last model used.
4. **The cost line** shows the model, mode, calls and time, for example "GPT · quick roast · 1 call · about 10 seconds · uses your OpenAI key". If the model already answered, it adds "replaces GPT's current result".
5. **A hint** appears after a roast, while the dropdown still shows an answered model and unasked models remain: "Want another opinion? Pick another model in the list to compare."
6. **While a model runs**, its strip card says "Roasting…", a dashed pill appears, and the progress panel shows each critic. Clicking another pill shows that model's results meanwhile.
7. **Each opinion opens as a model pill**: Claude | GPT | Gemini. Pills look different from the Verdict | Critics | Report tabs.
8. **The agreement strip** shows each model's verdict and a one-line gist, with a summary: "Only one opinion so far", "Split: Rework vs Proceed with conditions" (a tie), or "2 of 3 say Rework".
9. **"Where they split"** appears when verdicts differ. It names which models said what, then the core disagreement drawn from their biggest tensions.
10. **Editing the text** shows a note: "You changed the text. The opinions below were for the previous text. They're still in All Roasts, on the left." Old opinions fade. The next click starts fresh with the new text.
11. A model that fails shows "Did not answer" in the strip and its tab; the others still show.

## Run history

> **Later change:** All runs and the "Your runs on this text" table were replaced by **All Roasts**, a side panel of checkboxes that drives the one results area at the top (see [Later changes](#later-changes)). Get another opinion became **Load this text** in that area, and Download as CSV was dropped. The rules below (lock to one spec and type, the comparison that adapts) still apply. See the README.

All runs sits at the bottom of the page, collapsed, with a count such as "All runs · 7 runs on 3 texts". It works even when nothing is pasted.

1. **The table lists every roast, newest first:** date, name, type, run, model, mode, findings, verdict, time and Text ID. Runs with the same Text ID were on exactly the same text. **Download as CSV** saves the whole list.
2. **Tick runs to open them** below the table, each as a pill with the usual Verdict, Critics and Report views.
3. **Only runs of the same spec and type can be compared.** The first tick locks the table: other specs and types grey out, and a line says "Comparing runs of … (Specification)" with a **Clear** button (now on the spec's card in All Roasts). A different type is judged against a different bar, so it never counts as comparable. A run ticked outside the lock is unticked with the reason.
4. **The comparison adapts to what is ticked:**
   - **Same text:** "Do these runs agree?" with the agreement summary and where they split. The difference comes from the models or modes, not from edits.
   - **Different versions:** "How did the verdict change?" Runs are grouped by version (V1, V2…) with an arrow between them, and a headline such as "Better: Rework → Proceed with conditions".
   - **A mix:** grouped by version, each group with its own agreement line.
5. A spec counts as the same when its **name** (first heading or line) and type match. Versions are numbered in the order their texts were first roasted.

## Get another opinion on a past run

> **Now:** this button is now **Load this text**, in the results area at the top. It appears when the ticked runs are on a different text from the one in the box, with a line saying which version it would load. Download as CSV was dropped. Steps 2, 3 and 5 still apply.

1. **Get another opinion** sits next to Download as CSV and is enabled once a ticked run's text is known.
2. Clicking it scrolls to the top with a note, for example "Loaded V2 of Scheduled audit-log export (Specification), with 2 earlier opinions."
3. It restores the text, type and optional context, and the **latest opinion per model** on that exact text and type. Models already asked are ticked, unasked ones come first, and the button names the next one: "Get Gemini's opinion".
4. If several versions are ticked, it loads the newest. The button label stays short; the line under it says which version.
5. Runs saved before texts were kept show "This run was saved before texts were kept. Roast the same text once, and it can be reloaded."

## Consolidate findings

Once two or more models have roasted the same text and type, an invitation appears under the opinions (now in the one results area, whenever the ticked runs are on one text): "See all 3 opinions as one list", with **Consolidate findings** and "1 call with Claude · about 20 seconds".

**The view, top to bottom:**
1. **A roast line** about what most models raised, in the app's voice.
2. **A bottom line written by code**, so it always matches the lists: "Rework. 4 shared fixes and 2 open questions before engineering." On a tied vote it starts "Models split."
3. **What's working:** strengths two or more models agree on, tagged "3 of 3".
4. **If you fix only three things:** the top three fixes, chosen by code (raised by the most models, then severity), each with a tick box. **Show all N fixes** opens the rest; fixes only one model raised are labelled "Worth a look".
5. **Open questions:** disagreements between models (both sides kept, never decided) and the questions critics asked, merged, each with who can answer it ("→ ask security").
6. **Next move:** one or two sentences.
7. **Sources on every line:** hover the ? next to a fix, or click any other line, for its quote from the spec and the findings it came from, such as `Claude SEC-1 · GPT SEC-2`.

**A checklist that follows the spec.** Ticks are saved. When a newer version of the same spec and type is consolidated, the judge marks each earlier fix as landed or still open, citing the new findings that still raise it. The view then shows "Since V1: ✓ 3 of 4 fixes landed · 1 still open · 2 new", and tags fixes "still open" or "new".

**How it stays neutral and short:**
- One call to the **judge** model, set in `models.toml` (Claude by default). It sees the opinions as A, B and C in random order, and only their findings, strengths and questions: no names, roast lines, headlines or verdicts.
- The judge groups findings that make the same point, never picks a winner, keeps every line to 12 words and avoids a list of filler words.
- Code checks that every finding and strength is used exactly once, every cited ID exists, contradictions cite two reviewers, and lines are short. If not, the reply goes back once with the problems listed; if it still fails, the app repairs it (missing items listed on their own) and shows a warning.
- Sections, the bottom line and the top three are worked out by code, never by the AI.
- Results are saved, so reopening costs nothing. A new opinion makes the invitation come back.

**Strengths.** Every critic names 0 to 2 real things the artifact gets right for its area, with a quote that is checked like a finding's. Never invented praise. Runs from before this change have none (prompt version v1.1).

## Models and keys

- **At launch: Claude, GPT and Gemini.** Llama and Mistral come later, once they handle the JSON format reliably.
- Each model uses its maker's key: Claude on `LLM_API_KEY`, GPT on `OPENAI_API_KEY`, Gemini on `GEMINI_API_KEY` (Google AI Studio has a free tier). If a model's own key is missing and `OPENROUTER_API_KEY` is set, it goes through OpenRouter instead.
- Models are listed in a config file: display name, provider, model ID and an optional OpenRouter fallback. Defaults: `gpt-6.2-sol` (strong, and a quarter of the price of the flagship `gpt-6.3-astra`) and `gemini-flash-latest` (an auto-updating alias on the free tier).
- Without its key, a model shows "(needs OpenAI key)" or "(needs Gemini key)" in the list and the button is disabled with a hint on how to add it.

## Cost and time

- Extra opinions follow the Deep mode toggle: a quick roast is 1 call per model, a deep roast is 5.
- Opinions run one at a time, when the user clicks. Nothing runs automatically.
- Consolidate findings is one more call, with the judge model, about 20 seconds. A saved consolidation reopens for free.

## Data

- Each opinion is a normal run in `runs.jsonl`, in the same review session as the first (same text). Each run now also keeps its text, so it can be reloaded.
- `consolidations.jsonl` keeps each consolidation with the runs it was built from. `checklist.json` keeps ticked fixes. Both stay on the user's computer and are not committed.
- Re-running a model shows the newest result; both runs stay in the log.
- The "Your runs on this text" table gains a **Model** column. (Now removed: the **All Roasts** side panel shows each run's model.)
- The Report tab downloads one file per model; the combined report (V1.2, now built) downloads from the consolidated view.

## Acceptance criteria

- [x] The Model dropdown lists unasked models first and ticks answered ones.
- [x] The button label matches the four cases above.
- [x] A new model adds a pill; the same model replaces its result; edited text starts fresh with a note.
- [x] The agreement strip shows every model's verdict, handles ties, and counts agreement correctly.
- [x] One model failing never hides the others.
- [x] Without their keys, GPT and Gemini are marked and the button is disabled with a hint.
- [ ] GPT and Gemini replies pass the same validation and rules as Claude's (needs live testing).
- [x] All runs (now the **All Roasts** side panel) lists every run; ticking locks to one spec and type; the comparison adapts to same text, versions or a mix.
- [x] Get another opinion (now **Load this text**) restores the text, type, context and latest opinion per model.
- [x] Consolidation uses every finding and strength exactly once, checks every citation, and decides sections by code.
- [x] A newer version reports which earlier fixes landed and which are still open.
- [x] Tests cover all of the above with fake models.

## Open questions

- [ ] When do Llama and Mistral join the list, and what reliability bar must they meet?
- [ ] How reliable is the "fixes landed" check on real edits? Measure it before relying on it.
- [ ] Does the consolidation change with a different judge model? Try GPT or Gemini as judge on the same runs.

## Prototype

[`prototypes/01-second-and-third-opinion/`](prototypes/01-second-and-third-opinion/): the clickable flow and user journey for more opinions, run history, Get another opinion, and Consolidate findings. See its [README](prototypes/README.md) for which board shows what.

## Later changes

Changes made after V1.1 was built, from trying it with real runs. The README describes the current behaviour.

- **One results area, driven by a side panel.** All runs became a side panel of checkboxes, first called Your runs and now **All Roasts**. Whatever is ticked shows in the one results area. The Current / All Roasts switch was tried and removed: the panel lists every roast.
- **Reviewing shows only results.** Ticking a run hides the input ("What are you reviewing?", the paste box and the roast controls) and shows only its results. For a past text, **Load this text** puts it back in the box. For the text you were working on, **Back to this roast** returns to it.
- **+ New Roast** at the top of the panel gives an empty box for something new. A roasted or loaded text goes (it stays in All Roasts); a draft that was never roasted stays. It is greyed out on the new roast page until a roast is finished, because there is nothing to move on from yet; it is not hidden, so the list below never jumps. **Start fresh**, under the roast button, empties the box.
- **Try a sample.** While the box is empty, a link under the roast button fills it with the sample spec, so a first visit has something to roast. It takes the spot of Start fresh and starts no roast.
- **Greyed-out note.** "Others are greyed out…" shows only when All Roasts holds another spec.
- **Folding cards.** Each spec in All Roasts is a bordered card. The arrow by its name folds its runs away or shows them; a folded card keeps its ticks and shows how many. **Expand all** and **Collapse all**, next to the All Roasts heading, do it for every card.
- **Clear on the card.** The Clear button moved from the bottom of the panel to the card with ticks, next to its name, and works while the card is folded. It unticks that spec's runs across all versions and models. Only one spec can be ticked at a time, so one Clear is enough.
- **Verdict meanings.** The Referee gets a definition of each verdict, and the app shows its meaning with the verdict (prompt version v1.2).
- **Gaps from the V1 checklist.** In a deep roast the critics now get the optional context, not only The Referee. A critic that did not answer is named to The Referee and in the rule note. A finding whose quote is not in the text says so on screen and in the report (prompt version v1.3).
- **Buttons.** New Roast is grey with bold black text and a thin border. Red buttons always have white text, and Roast it is a paler red until there is enough text.
- **Fix.** A model pick holding the dropdown's label ("✓ Claude") instead of the model ID no longer crashes the app.
- **Background notes.** Optional context has a text box, "Anything the critics should know?", up to 1,500 characters. The critics and The Referee treat it as unverified information, not instructions: it helps them avoid findings that do not apply, but does not excuse gaps in the text, cannot be quoted as evidence and does not feed the verdict rules. It is saved with the run, restored by Load this text, and shown in the report with the other optional context. Results say so when the ticked runs were given different optional context (prompt version v1.4).
