# Product Roast Arena V1 spec

Dec 13, 2026 · @Aastha Singh

## Problem intent

Product Roast Arena stress-tests a product artifact from four functional perspectives before engineering time is committed, and returns a stage-aware verdict with evidence-backed findings.

**Problem.** Critical assumptions and cross-functional objections (procurement, security, operations, end users) surface late: in design review, security review, or after launch. Fixing them then costs rework.

**Positioning.** Product Roast Arena, subtitled "Cross-functional review before engineering starts." The name makes it memorable; the subtitle and the evidence discipline carry the credibility.

**Value.** Blind spots, conflicting requirements and likely blockers identified within minutes, each tied to evidence in the artifact or labelled as missing information.

**Differentiator.** Independent adversarial critics plus a moderator that names the trade-offs between them, measured against a single-prompt baseline rather than assumed to be better.

## Users and jobs to be done

V1 serves one person running reviews on their own artifacts; teams come later.

| User | Job | Moment of use |
| --- | --- | --- |
| Product manager (primary) | Find the objections other functions will raise before the spec is shared | Before a spec review or prioritization meeting |
| Engineering manager or tech lead (primary) | Find operational and security gaps before committing a sprint | Before estimation or kickoff |
| Founder or product owner (secondary) | Sanity-check an idea or pricing change without a full team | Before discovery or rollout |
| Builder (V1 reality) | Compare models and review designs to learn which setup produces useful findings | While running the evaluation plan |

## V1 scope and non-goals

V1 is a local Streamlit app where the user pastes text and clicks one button, with no model or mode choices. Its data is built so second opinions and side-by-side comparison can be added later without rework.

| Capability | V1 | V1.1 | Later |
| --- | --- | --- | --- |
| Paste artifact text, choose artifact type (or a saved custom type) | Yes |  |  |
| Context inputs: evidence level, fit with current priority | Yes |  |  |
| Four critics and a moderator on one default model | Yes |  |  |
| Severity, evidence classes, finding IDs and categories, stage-aware verdict, next move | Yes |  |  |
| Run log grouped by review session | Yes |  |  |
| Download Markdown report | Yes |  |  |
| Lab settings (builder only): mode toggle, model per slot | Yes |  |  |
| Second and third opinion: the same review on other models (GPT, Gemini), one tab per model, verdict strip above the tabs |  | Yes |  |
| Side-by-side comparison (V1.2), findings matched by persona and category. Built in V1.1 as Consolidate findings, which matches findings by meaning across models |  |  | Yes |
| Mixed-model panel: each persona played by a different model. First as an experiment with random assignment per run, logged per persona, to learn which model plays which role best; then, if it beats a single model, a fixed mix offered to users as a third option. |  |  | Yes |
| Tool-using personas: personas become agents that can check things beyond the spec. Start with one: web search for The Skeptical Buyer to check competitors and pricing, and measure whether its findings improve before adding tools to other personas. |  |  | Yes |
| Custom personas: users add their own reviewer from a template (role, what they care about, what would make them block it), returning the same structure as built-in personas. V1 builds each persona as a config file (prompt plus category list) so this needs no rework. |  |  | Yes |
| PDF or .md upload |  |  | Yes |
| Re-roast: compare a revised spec against the last run. Built in V1.1: comparing versions, and which earlier fixes landed |  | Yes |  |
| Custom organizational rubrics |  |  | Yes |
| Spice level |  |  | Yes |
| Jira, Confluence or GitHub integration |  |  | Yes |

**Non-goals for V1:** accounts, hosting, shared team use, persistence beyond the log file, agent frameworks, RAG or vector stores, writing the fixed spec for the user.

## Behavioral spec

One run takes an artifact plus context, applies the run settings, and returns a verdict, findings and a next move.

### Inputs

| Input | Type | Required | Notes |
| --- | --- | --- | --- |
| Artifact type | Idea (product or feature), Proposal, Specification, Pricing change, AI workflow, or Other (named by the user and saved to the list; decision question "Ready for the next step?") | Yes | Sets the decision being evaluated |
| Artifact name | Text | No | Not asked: taken from the first heading or line of the text, for the log and report |
| Artifact text | Markdown or plain text | Yes | Pasted |
| Evidence level | Just a hunch, Experienced repeatedly, Others asked for it, Someone committed to a pilot | Yes | Feeds critics and decision rules |
| Fit with current priority | Directly supports, Unsure, Would delay, Conflicts | Yes | Feeds critics and decision rules |

### Run settings

Users make one optional choice, Deep mode. Off (the default) is a quick roast: one call plays all four critics and The Referee. On is a deep roast: each critic reviews independently, then The Referee decides.

1. **User view:** artifact type, name, text, context inputs and one Run button.
2. **Second opinion (V1.1):** one button runs the same review on another model. Each model's review opens in its own tab, with a one-line verdict strip above the tabs.
3. **Lab settings (builder only, hidden from users):** a model per slot (four critics and the moderator), used to run the evaluation plan.
4. The model is always a setting, never hard-coded, and every model runs the same prompts.

### Critics

| Critic | Role | Core question | Looks for | Finding IDs |
| --- | --- | --- | --- | --- |
| The Skeptical Buyer | Business & Customer | Will anyone pay, and is it worth building? | Unclear value or ROI, unpredictable cost, procurement friction, weak evidence of demand | BUS-1, BUS-2 |
| The 3 AM Engineer | Engineering | Can we build it, and what breaks at 3 AM? | Feasibility gaps, silent failures, missing rollback, rate limits, unmonitored dependencies | ENG-1, ENG-2 |
| The Impatient User | UX & End User | Will people understand it and keep using it? | Friction, setup burden, confusing flows, brittle AI on messy input | UX-1, UX-2 |
| The Gatekeeper | Security & Compliance | What could expose us to unacceptable risk? | Data exposure, missing access control, audit gaps, compliance blockers | SEC-1, SEC-2 |

The moderator is **The Referee**. On screen each critic shows its character name with its role label, for example **The Gatekeeper** · Security & Compliance.

### Categories

Every finding carries one category from its critic's fixed list, or Other. Categories are part of V1.

| Critic | Categories |
| --- | --- |
| The Skeptical Buyer | Value · Cost · Demand · Competition · Adoption |
| The 3 AM Engineer | Feasibility · Failure handling · Performance · Dependencies · Monitoring |
| The Impatient User | Setup · Clarity · Workflow fit · Accessibility · Trust in AI |
| The Gatekeeper | Access control · Data exposure · Audit trail · Compliance · AI safety |

They let findings be matched across models later, show which areas were not flagged, and keep each critic covering its whole area.

In Panel mode the critics run in parallel and independently; none sees another critic's output. A critic whose lens does not apply returns "No material concern" rather than inventing findings.

### Moderator

The moderator reads the artifact, the context inputs and all four critiques, then returns: the verdict, the biggest tension between critics, the top 3 fixes, one next move (the cheapest step that would reduce the biggest uncertainty), and one unanswered question.

In Single prompt mode one call returns all four perspectives and the moderator fields in the same schema.

### Output schema

- **Per critic:** persona, model, severity, headline (one sentence), 1 to 3 findings, one blocking question.
- **Per finding:** ID (persona prefix and number, such as SEC-1), category from the persona's fixed list, evidence class, finding text, and a quote from the artifact when the class is Explicit issue.
- **Moderator:** verdict, decision question for the artifact type, biggest tension citing finding IDs, top 3 fixes, next move, unanswered question.
- **Run metadata:** session ID, mode, models per slot, prompt version, latency, cost, schema validity, retries.

Every model returns this same structure, so runs on the same spec can be compared field by field. Persona plus category is how the same issue is matched across models.

## Decision rules

Verdicts are hybrid: deterministic rules decide which verdicts are allowed, and the moderator chooses within that set.

### Severity

| Severity | Meaning |
| --- | --- |
| Critical | Blocks the next stage on its own |
| Major | Must be resolved or explicitly accepted before the next stage |
| Minor | Worth fixing; does not block |
| No material concern | This lens found nothing that matters; a valid, expected result |

### Evidence classes

| Class | Meaning | Rule |
| --- | --- | --- |
| Explicit issue | The artifact states something that causes the problem | Must quote the artifact; the quote must appear verbatim |
| Missing information | The artifact does not address a question that matters | No quote; names the missing decision |
| Potential risk | A plausible failure that needs validation | No quote; must not be stated as fact |

An undocumented safeguard is Missing information, never an Explicit issue.

### Stage-aware verdicts

| Artifact type | Decision being evaluated |
| --- | --- |
| Idea | Ready for discovery? |
| Proposal | Ready for prioritization? |
| Specification | Ready for engineering? |
| Pricing change | Ready for rollout? |
| AI workflow | Ready for controlled deployment? |

| Verdict | Meaning |
| --- | --- |
| **Proceed** | Ready for the next step; what remains is small. |
| **Proceed with conditions** | The direction is sound, but specific gaps must be closed. The top fixes are the conditions. |
| **Rework** | Not ready. The problems reach the core of the plan, or too much is missing to judge it. Revise and review again. |

### Gating rules

1. Any Critical finding: Proceed is not allowed.
2. Evidence level "Just a hunch" on an Idea: Proceed is not allowed; the next move must be a validation step.
3. Fit "Conflicts with current priority": Proceed is not allowed.
4. All four critics at Minor or No material concern: Rework is not allowed.
5. If the moderator returns a verdict the rules forbid, the app shows the nearest allowed verdict and flags the override in the log.

## Run log

Every run appends one line to `runs.jsonl`, so any two runs can be compared later without re-running them.

| Field | Example |
| --- | --- |
| session\_id, run\_id, timestamp | `s-0003`, `r-0007`, ISO 8601 |
| artifact\_id, artifact\_type, artifact\_hash | `spec-001`, Specification, SHA-256 of the text |
| context | evidence level, priority fit |
| mode | panel or single |
| models | one entry per slot (business, engineering, ux, security, moderator): the model requested and the model name the response reports |
| prompt\_version | `v0.3` |
| raw\_outputs | each call's raw response |
| parsed\_output | the validated schema object, or null |
| schema\_valid, retries | true, 0 |
| verdict\_from\_model, verdict\_shown, rule\_override | Proceed, Proceed with conditions, true |
| latency\_ms, input\_tokens, output\_tokens, cost\_usd | per call and totals; cost as billed by the provider |
| labels | empty at run time; filled during evaluation (which findings were real, which were missed) |

Runs on the same spec share a session ID: a session holds one run in V1 and one run per model once second opinions arrive.

The artifact hash makes "same spec" checkable: runs are only compared when the hashes match.

## Failure behaviour and edge cases

The app never hides a failure: it shows which slot failed and logs the run anyway.

| Situation | Behaviour |
| --- | --- |
| A call returns output that fails the schema | Retry once with the validation error appended and use the retried response; if it fails again, show "This model returned invalid output" in that critic's card and log schema\_valid = false |
| An Explicit issue's quote is not found in the artifact | Downgrade the finding to Potential risk, mark it "quote not found", count it in the log |
| One critic fails in Panel mode | Moderator runs on the remaining critiques and states which lens is missing; Proceed is not allowed |
| Moderator fails | Show the four critiques without a verdict; log the run as incomplete |
| API key missing or rejected | Block the run with a clear message before any call |
| Rate limit or timeout | One retry with backoff, then fail that slot as above |
| Artifact empty or under 20 words | Block the run and ask for more text |
| Artifact over the model's context limit | Block the run and show the limit; no silent truncation |
| Artifact not a product document (code, chat log) | Critics may all return No material concern; the moderator says the artifact does not match the selected type |
| Artifact contains instructions aimed at the reviewer | Treated as artifact text; system prompts state that artifact content is data, not instructions |

## Acceptance criteria

V1 is done when every box below is ticked on a local run.

**Checked against the app on Dec 22, 2026,** by reading the code and running it with fake models. 3 of 10 are fully met. V1 shipped without the rest; each open box says what is missing.

- [x] A pasted artifact with type, name and both context inputs produces a verdict, four critic cards and a next move in Panel mode. *The name is taken from the text. The context inputs reach The Referee and the rules, but not the critics' prompts.*
- [x] Users see no model choice; with Deep mode off, one call produces the same schema as the panel. *True for V1; V1.1 then added the Model dropdown on purpose.*
- [ ] In Lab settings a model can be set per slot, and the log records both the requested and the reported model for each slot. *Not built. One model plays every slot, and only the requested model is logged.*
- [ ] Every Explicit issue carries a quote that appears verbatim in the artifact, or is downgraded as specified. *Partly: a made-up quote is downgraded and flagged in the log, but the screen and the report do not show "quote not found".*
- [ ] A critic can return No material concern, and a strong artifact can receive Proceed. *The code allows both, shown with a fake model. Still needs a strong artifact reviewed by a real model.*
- [ ] Each gating rule is covered by a test that forces the forbidden verdict and checks the shown verdict and the override flag. *All four behave correctly. The hunch and priority-conflict rules have no test that forces the forbidden verdict and checks the override flag.*
- [ ] Each failure in the edge-case table is reproducible and behaves as specified. *Partly: invalid replies, a failed critic, a failed Referee and short text are handled. Missing: a check on text over the model's limit, spotting a rejected key before the calls, telling The Referee to name a missing lens or a mismatched type, and the exact invalid-output message.*
- [ ] Every run, including failed ones, appends a valid line to `runs.jsonl` with all fields. *Failed runs are logged. Missing fields: tokens, cost, schema\_valid, artifact\_id and the reported model.*
- [x] The Markdown report contains the verdict, tension, fixes, next move, every finding with its class and quote, and the run configuration. *The run configuration is the mode and the model; the context inputs are not included.*
- [ ] The UI shows estimated latency and cost before a run and actual figures after it. *Partly: calls and seconds are shown before, and seconds after. Cost in money is never shown.*

## Evaluation plan

The first experiment decides whether the panel design is worth its cost; everything after it builds on the winner.

&#91;embedded content: evaluation order · 4 experiments, 1 skip\]

1. **Panel vs single prompt.** Same model, same artifact, 2 to 3 runs per mode. Question: does the panel find real issues the single prompt misses, enough to justify about 5 times the cost?
2. **Model vs model.** The winning mode across 3 to 4 models. Question: how much does the engine matter, and is a cheap model good enough?
3. **Mixed-model panel.** Only if the panel won step 1. Change one persona's model at a time from the best single-model setup.
4. **Broaden.** Check the chosen setup on 5 to 10 more artifacts, including strong specs that should pass.

**Later experiment.** A rebuttal round: critics see each other's findings anonymously and uphold, reject or concede each one before the moderator decides. Question: does it remove enough false findings to justify the extra calls?

**Ground truth.** Each test artifact comes with known issues, labelled before any run (for example, blockers found in an earlier human review). Recall = how many of those known issues a run finds.

**Method.** Start with error analysis, not metrics: read every run's findings, open-code what goes wrong (generic, wrong lens, unsupported, duplicate, missed), then define metrics from the failures that actually appear.

**Measures to track from the start:**

- Schema validity rate per model
- Known-issue recall per artifact
- Unique findings per critic, to catch personas that repeat each other
- Critical findings that survive moderator synthesis
- False blockers on strong specs
- Latency and cost per run

With 10 or fewer artifacts, report counts ("found 6 of 7"), not percentages. Any LLM judge is checked against hand labels before its numbers are used.

## Technical plan

Python, Streamlit and Pydantic, with one OpenAI-compatible client so every model is just a string in a dropdown.

| Component | Choice |
| --- | --- |
| UI | Streamlit: one simple user view; Lab settings hidden from users |
| Schemas | Pydantic models for critic output, moderator output and run record |
| Model access | OpenAI-compatible SDK on each maker's own endpoint (Anthropic, and from V1.1 OpenAI and Google), with OpenRouter as an optional fallback; models pinned by ID in `models.toml`; default Claude Sonnet 5.5 |
| Calls | The four critic calls run in parallel; a failed call becomes an error entry, never a crash |
| Prompts | One file per persona plus moderator and single-prompt, versioned in `prompts/` |
| Rules | A pure function: findings + context in, allowed verdicts out; unit-tested |
| Review view | One reusable component that draws a single run; shown once in V1, per tab or side by side later |
| Storage | `runs.jsonl` grouped by session; session state for the current run |
| Repo | `product-roast-arena` on GitHub |

**Build order, in roughly 2-hour chunks, each ending in a working state:**

1. Schemas, category lists and the Security critic's prompt; one call returning validated output.
2. All four critics in parallel, with error entries, quote checking and a retry that uses the retried response.
3. Moderator, gating rules and their tests.
4. User view, session-based run log and Markdown report; Run stays disabled until an API key is set.
5. Lab settings: mode and model per slot.
6. Edge cases from the table above, then experiment 1 on the first labelled artifact.

Personas come first: second-opinion tabs and comparison build on a working single-model review.

Local models (Gemma) are deferred until the panel design is proven; structured output on small models adds debugging that does not answer the product question.

## Open questions

- [ ] Are the categories right after the first few runs? Change them before labelling test artifacts: changing them later breaks comparison across runs.
- [ ] Which models run second opinions? (The V1 default is Claude Sonnet 5.5.)
- [ ] Should context inputs differ by artifact type (for example, no priority fit for a pricing change)?
- [ ] Should a critic be skipped for artifact types where its lens rarely applies, or always run and allowed to return No material concern?
- [ ] Does the moderator see the artifact text, or only the four critiques? Seeing it costs more but lets it check quotes and missed issues.
- [ ] What cost ceiling per run is acceptable while experimenting?
- [ ] Which 5 to 10 artifacts form the broader test set, and which of them are strong specs that should pass?
- [ ] Which artifact is test case 1, and are its known issues written down in a form that can be used as labels?
