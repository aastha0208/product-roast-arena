# Product Roast Arena
**Four AI critics roast you so your customers don't have to. Then a moderator weighs their views into one verdict.**

Paste an idea, proposal, spec, pricing change or AI workflow. Four critics review it:

- **The Skeptical Buyer** (Business)
- **The 3 AM Engineer** (Engineering)
- **The Impatient User** (UX or Customer)
- **The Gatekeeper** (Security and Compliance)

Then The Referee gives a stage-aware verdict: Proceed, Proceed with conditions, or Rework, names the biggest tension between the critics, and suggests the next move.

<img width="860" height="538" alt="product-roast-arena-demo" src="https://github.com/user-attachments/assets/36706fb9-6604-47d7-9895-efb378bfd873" />

https://github.com/user-attachments/assets/de2c6dfa-5c9c-412c-8a21-648ee7aa318c

*The demo is the real app with sample replies in place of live AI calls, so answers arrive faster than they will for you.*

## Status

V1 is built: a Streamlit screen where four critics review the artifact, each with its own colour, icon and one-line gut reaction, then The Referee weighs their views into one verdict, checked by plain-code rules. Results open on a Verdict tab (colour-coded banner, top fixes and a scorecard per critic), with Critics and Report tabs beside it, and a live progress view shows each critic finishing. Every run is saved to runs.jsonl and can be downloaded as a Markdown report. A Deep mode toggle switches between a quick roast (one call plays all four critics) and a deep roast (four independent critics, then The Referee), and past runs can be compared.

V1.1 adds more opinions: pick GPT or Gemini in the Model dropdown next to the roast button, and each model's review opens in its own tab, with a strip showing where the verdicts agree and where they split. **Consolidate findings** then turns all the opinions into one short page with a checklist that follows your spec across versions, and **All Roasts**, a side panel on the left, keeps every roast so you can compare versions or reload a past text. Each version's spec, prototypes and experiments are in `docs/v1/`, `docs/v1.1/` and so on.

## Roadmap

| Phase | What it adds | Status |
| --- | --- | --- |
| **V1** | Four critics and The Referee, quick and deep roasts, stage-aware verdict, live progress, Markdown report, run history ([spec](docs/v1/spec.md)) | ✅ Shipped (`v1.0`) |
| **V1.1** | More opinions on GPT and Gemini, consolidated findings with a checklist, run history, and comparing versions of a revised spec ([spec](docs/v1.1/spec.md)) | Built, testing with real models |
| **V1.2** | A combined report download: every model's review and the consolidated view in one file | Built, with tests |
| **Later** | Mixed-model panel (each critic on a different model), critics that use tools (starting with web search for The Skeptical Buyer), custom critics, PDF and .md upload, team rubrics, Jira, Confluence and GitHub integration | Ideas |

## What's here

| Path | What it is |
| --- | --- |
| `docs/v1/spec.md` | V1 spec: problem, scope, behaviour, decision rules, run log, edge cases, acceptance criteria, evaluation plan, technical plan |
| `docs/v1/prototypes/01-review-screen/` | First prototype: review screen with mode and per-persona model settings |
| `docs/v1/prototypes/02-second-opinion/` | Explores a "second opinion" flow: the same review on other models, compared |
| `docs/v1/prototypes/03-v1-with-experiment/` | V1 direction: one simple user view, plus an experiment panel comparing Panel and Single prompt modes |
| `docs/v1/prototypes/04-visual-refresh/` | The shipped look: critic colours and roast lines, verdict banner, scorecard, tabs, live progress |
| `docs/v1/experiments/` | Real reports from the Panel vs Single prompt experiment |
| `docs/v1.1/spec.md` | V1.1 spec: more opinions, run history, reloading a past text and Consolidate findings, plus the later layout changes |
| `docs/v1.1/prototypes/` | V1.1 prototypes: more opinions, run history, reloading a past run, and the consolidated view ([which board shows what](docs/v1.1/prototypes/README.md)) |
| `docs/media/` | Demo GIF and video |
| `app.py`, `arena/` | The Streamlit app and the review engine: critics, The Referee, rules, run log, report |
| `personas/`, `prompts/` | Each critic's prompt and categories, and The Referee's instructions |
| `models.toml` | The models in the Model dropdown. Add a block to offer another one |
| `examples/` | A sample spec to try, with problems planted in it |
| `tests/` | Tests that use a fake model, so they need no API key |

The prototypes are Claude Design canvases (`Main.dc.html` plus `canvas.json`). They run inside Claude Design, not as standalone web pages. Findings shown in them are illustrative sample data.

## How the design evolved

1. **Review screen.** Started with user-facing settings for mode and model per persona.
2. **Second opinion.** Explored running the same review on several models and grouping findings by agreement.
3. **V1.** Settled on no settings for users: one default model (Claude Sonnet 5.5), one button. Second opinions move to V1.1, and side-by-side comparison comes later. The data is structured from day one (finding IDs, fixed categories per persona, review sessions) so comparison can be added without rework.
4. **Visual refresh.** Gave each critic a face (colour, icon, a one-line roast), made the verdict a colour-coded banner with a scorecard, split results into tabs, and added live progress.
5. **V1.1.** Added GPT and Gemini on their own keys, then run history, reloading a past text, and Consolidate findings: findings from all models matched into one short page, with sections counted by code rather than by the AI, and a checklist that tracks which fixes landed in the next version.
6. **Roasting vs reviewing.** Past runs moved to **All Roasts**, a side panel of folding cards. Reviewing a run shows only its results; **+ New Roast** brings the input back. Bolder ideas (a Summary tab, merging opinions automatically, Ask all models) were prototyped and are still open. See the [V1.1 spec's Later changes](docs/v1.1/spec.md#later-changes).

## How to use it on your own computer

No coding experience needed. The first setup takes about 15 minutes. After that, starting the app takes two commands.

### What you need

- A computer running Windows or macOS.
- **Python 3.10 or newer.** It's free; you'll install it in step 1.
- **A Claude API key.** This is a password that lets the app talk to Claude. It's paid by usage, so you'll need to add a payment method. A quick roast makes 1 call to Claude, and a deep roast makes 5.

### One-time setup

**1. Install Python**
- Download it from [python.org/downloads](https://www.python.org/downloads/) and run the installer.
- **Windows:** on the first screen, tick **"Add python.exe to PATH"** before clicking Install.

**2. Download this project**
- On this page, click the green **Code** button, then **Download ZIP**.
- Unzip it somewhere easy to find, such as your Documents folder. You'll get a folder called `product-roast-arena-main`.

**3. Open a terminal in that folder**

A terminal is a window where you type commands.
- **Windows:** open the folder in File Explorer, click the address bar, type `powershell` and press Enter.
- **Mac:** open the **Terminal** app, type `cd ` (with a space after it), drag the folder into the window, and press Enter.

**4. Install what the app needs**

Copy this line into the terminal and press Enter. It takes a minute or two.
```
python -m pip install -r requirements.txt
```
On a Mac, if it says `python: command not found`, use `python3` instead of `python` here and in every later step.

**5. Get your Claude API key**
- Sign in or create an account at [platform.claude.com](https://platform.claude.com), and add a payment method under Billing.
- Go to **Settings → API keys** and click **Create key**.
- Copy the key. It starts with `sk-ant-`, and it is shown **only once**, so keep it somewhere safe.

**6. Put your key into the app**
- In the project folder, make a copy of the file `.env.example` and name the copy `.env` (just a dot and "env", nothing else).
- Open `.env` in Notepad (Windows) or TextEdit (Mac).
- Replace `your-anthropic-api-key` with your key, then save.

It should look like this:
```
LLM_API_KEY=sk-ant-...your key...
LLM_BASE_URL=https://api.anthropic.com/v1/
LLM_MODEL=claude-sonnet-5-5
```
Your key stays on your computer. The `.env` file is never uploaded to GitHub, and you should never paste your key into a chat or an email.

> **Can't see `.env.example`?** Files that start with a dot are hidden by default.
> - **Windows:** in File Explorer, choose **View → Show → Hidden items**.
> - **Mac:** press **Cmd + Shift + .** in Finder.

### Optional: compare with GPT and Gemini

Claude works with just the key above. To also ask GPT and Gemini, add their keys to the same `.env` file. You can add one, both, or neither.

1. **GPT:** create a key at [platform.openai.com/api-keys](https://platform.openai.com/api-keys). OpenAI charges per use, so add some credit under **Billing** first.
2. **Gemini:** create a key in Google AI Studio at [aistudio.google.com/apikey](https://aistudio.google.com/apikey). Gemini has a free tier with lower limits, so you can start without paying. On the free tier, Google may use your prompts to improve its products, so avoid pasting anything confidential.
3. Open `.env` again, add the lines for the keys you have, then save and restart the app:
   ```
   OPENAI_API_KEY=sk-...your key...
   GEMINI_API_KEY=...your key...
   ```

A model without its key shows "(needs OpenAI key)" or "(needs Gemini key)" in the list. Which model versions are used is set in `models.toml`.

**Prefer one key for everything?** You can use an [OpenRouter](https://openrouter.ai) key instead (`OPENROUTER_API_KEY=...`). The app uses it only for models whose own key is missing.

### Start the app

In the terminal, from the project folder, run:
```
python -m streamlit run app.py
```
Your browser opens the app at `http://localhost:8501`. The app runs only on your computer; nobody else can see it.

**To stop it:** go back to the terminal and press **Ctrl + C**.

**Next time:** open a terminal in the project folder (step 3) and run the same command. You don't need to repeat the setup.

### Update to the latest version

Stop the app first (**Ctrl + C** in its terminal).

- **If you downloaded the ZIP:** download and unzip a fresh copy (step 2), then copy these files from your old folder into the new one, skipping any you don't have:
  - `.env`: your API keys
  - `runs.jsonl`: your past roasts
  - `consolidations.jsonl` and `checklist.json`: your consolidated findings and ticked fixes
  - `custom_types.json`: the types you saved
- **If you use Git:** run `git pull` on `main`. Your files stay where they are.

Then run step 4 again, in case the app needs something new, and start it.

### Roast something

1. **Pick what you're reviewing.**
   - **Idea:** an early product or feature idea.
   - **Proposal:** has a why and a rough scope.
   - **Specification:** detailed enough to build.
   - Also: **Pricing change** or **AI workflow**.
   - Choose **Other…** to name and save your own type.
2. **Paste your text** into the big box. It needs at least a few sentences. To try it out, click **Try a sample** under the empty box; it fills in the sample spec from `examples/audit_log_export.md`.
3. **Optional context** (you can skip this): say why you think it's needed and how it fits your current priorities, and add any background the critics should know, such as who it's for, what you've tried or what's already decided (up to 1,500 characters). The critics and The Referee both take it into account. Background helps them understand the situation, but they still flag anything your text itself should say. It is included in the downloaded report, so check it before sharing.
4. **Choose a mode.**
   - Leave **Deep mode** off for a quick roast, about 10 seconds.
   - Turn it on for a deeper review, about 20 seconds, where each critic works independently.
5. **Model** starts on Claude. Leave it for your first roast.
6. Click **Roast it** and watch the critics finish.
7. **Read the results:**
   - **Verdict:** Proceed, Proceed with conditions, or Rework, with the top fixes and a scorecard for each critic.
     - *Proceed*: ready for the next step; tidy up what remains as you go.
     - *Proceed with conditions*: the direction is sound; close the top fixes as you move ahead.
     - *Rework*: not ready yet; revise the plan, then roast it again.
   - **Critics:** each critic's reaction, findings and the question you must answer. If a critic quotes words that aren't in your text, the finding says so and counts only as a potential risk.
   - **Report:** click **Download report** to save this model's review as a file you can share. For all models in one file, see **Download combined report** below.

**Get another opinion.** Pick **GPT** or **Gemini** in the Model list. The button changes to **Get GPT's opinion**. Click it, and GPT's review opens in its own tab next to Claude's. The **Do the models agree?** panel shows each model's verdict and, if they disagree, where they split and which view to look at first. Models that have already answered are ticked (✓) in the list.

Edit your text and click **Roast it again** to see whether the fixes landed. Opinions about the old text fade, and a note says they're still in **All Roasts**, the side panel on the left.

**All Roasts**, the side panel on the left, lists every roast, grouped by what you reviewed (its name and type) and then by version (V1, V2…). Each spec is a card; click the arrow by its name to fold its runs away or show them again (a folded card keeps its ticks and says how many). **Expand all** and **Collapse all**, next to the All Roasts heading, do this for every card at once. Each run is a checkbox with its model, mode and verdict, and a small line under it with its findings, time and run ID. Runs under the same version (same Text ID) were on exactly the same text. Ticking a run shows only its results, without the input. **New Roast** at the top of the panel gives you an empty box for something new (a draft you never roasted stays); it is greyed out while you are already on a new roast, until that roast is finished. When you are looking at the text you were working on, **Back to this roast** returns to it; for a past text, **Load this text** puts it back in the box. **Start fresh**, under the roast button, empties the box. To make more room, close the panel with the arrow at its top; the arrow at the top left of the page opens it again.

The results area at the top shows whatever is ticked. After a roast, that text's opinions are ticked for you, so it works as before. Tick older runs to compare them, with the same Verdict, Critics and Report views. Only runs of the same spec and type can be compared: once you tick one, the others grey out, and **Clear**, next to that spec's name, unticks all its runs, whatever their version or model. Runs on exactly the same text answer **Do the models agree?** (or **Do these runs agree?** if you ticked the same model twice). Runs on different versions of your text answer **How did the verdict change?**, so you can see whether your fixes landed.

Once two or more models have roasted the same text, **Consolidate findings** turns everything they said into one short page:

- a one-line roast and a **bottom line**, such as "Rework. 4 shared fixes and 2 open questions before engineering"
- **What's working**: strengths two or more models agree on
- **If you fix only three things**, with **Show all** for the rest. Each fix has a tick box, and your ticks are saved.
- **Open questions**: where models disagree (both sides kept) and what the critics asked, each with who can answer it
- a **next move**

Hover the **?** next to a fix, or click any other line, to see its quote from your spec and the findings it came from, such as `Claude SEC-1 · GPT SEC-2`.

Click **Download combined report** to save all of this as one Markdown file: the consolidated view with every fix and your ticks, then each model's full review, so every source can be looked up in the same file. **Preview the file** shows it first. "What's working" is left out when no two models named the same strength.

When you consolidate a **newer version** of the same spec and type, it also tells you how the earlier fixes fared, for example "Since V1: ✓ 3 of 4 fixes landed · 1 still open · 2 new".

How it stays honest and short: it costs one call to the model set as `judge` in `models.toml` (Claude by default). The judge sees the opinions as A, B and C in random order, is told never to pick a winner, and must keep every line to 12 words without filler words. The app checks that every finding and strength is used exactly once, every citation exists and every line is short, and sends the reply back once if not. The bottom line, the sections and the top three are worked out by code, not by the AI. Results are saved in `consolidations.jsonl` and your ticks in `checklist.json`, both kept on your computer.

You'll find the button under the opinions in the results area, whenever the runs you tick are on exactly the same text (if you tick two runs of the same model, its latest is used). Critics name up to two strengths per roast from now on; older runs have none, so their consolidations show no "What's working".

To ask another model about a past text, tick its run and click **Load this text** in the results area. The text goes back into the paste box at the top, with its type, context and earlier opinions, and the models not yet asked come first in the list. If you ticked several versions, the newest one is loaded (the line next to the button says which). Runs saved before this feature only kept a fingerprint of the text, so roast that text once more to make it reloadable.

The run log (`runs.jsonl`) keeps the text of each run so it can be reloaded. It stays on your computer and is never uploaded to GitHub.

### If something goes wrong

| What you see | What to do |
|---|---|
| `python` is not recognized | Reinstall Python and tick **"Add python.exe to PATH"** (Windows), or use `python3` (Mac). |
| "Add your API key to the .env file" | Check that the file is named exactly `.env` (not `.env.txt`), is in the project folder, and contains your key. Then stop the app and start it again. |
| "Invalid API key" or "401" | The key was copied wrong or deleted. Create a new one and paste it into `.env`. |
| The **Roast it** button is pale and does nothing | Paste a few more sentences. It needs at least 20 words. |
| "Credit balance is too low" | Add credit or a payment method in the Claude Console. |
| A model shows "(needs OpenAI key)" or "(needs Gemini key)" | Add that key to `.env` (see "Optional: compare with GPT and Gemini"), then restart the app. |
| GPT or Gemini shows "Did not answer" | Check that key's credit or limits. On Gemini's free tier, a deep roast (5 calls) can hit the per-minute limit: wait a minute or use a quick roast. Other models' opinions are not affected. |
| No **Consolidate findings** button | It needs two or more models on exactly the same text and type, and hides while the text is edited. When you tick runs, the line under the comparison says what's missing. |
| "Consolidating did not work" | Check the judge model's key (`judge` in `models.toml`, Claude by default) and try again. |
| A ⚠ note at the top of the consolidated view | The judge's reply needed repairing: anything it missed is listed on its own, so nothing is lost. Consolidating again after a new opinion usually clears it. |
| **Load this text** is grey | That run was saved before texts were kept. Paste and roast the same text once, then it can be reloaded. |

### For developers

```bash
python -m arena.cli --file examples/audit_log_export.md                       # quick roast in the terminal
python -m arena.cli --file examples/audit_log_export.md --deep                # deep roast
python -m arena.cli --file examples/audit_log_export.md --deep --persona gatekeeper  # one critic
python -m arena.cli --file examples/audit_log_export.md --type Idea --evidence "Just a hunch"
python -m pytest                                                              # tests use a fake model, no API key needed
```

## Experiment: Panel vs Single prompt

**Question.** Do four independent critics plus a referee (5 calls) find more than one prompt that plays every role (1 call)?

**Setup.** The same spec (`examples/audit_log_export.md`), the same model (Claude Sonnet 5.5), one run in each mode. The spec has five problems planted in it. Full reports: [panel](docs/v1/experiments/audit-log-export-panel.md), [single prompt](docs/v1/experiments/audit-log-export-single.md).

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

## Stack

Python, Streamlit, Pydantic, and an OpenAI-compatible client. Claude is the default model; GPT and Gemini are reached with your own OpenAI and Google keys, with OpenRouter as an optional fallback.

## License

MIT. See [LICENSE](LICENSE).
