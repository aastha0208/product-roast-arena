# V1.1 prototypes

All V1.1 screens live in one Claude Design canvas, saved here as its source files. Boards import each other, so keep the files together. Sample data only.

| Files | What they show |
| --- | --- |
| `Main`, `Journey1` to `Journey6` | **More opinions.** The model is chosen in a dropdown next to the roast button, whose label says what will happen: Get GPT's opinion, or Roast it again. Shows asking a model, the agreement strip, a third model, and what happens when the text is edited. |
| `History`, `HistorySame`, `HistoryVersions`, `HistoryMix` | **Run history.** All runs lists every roast. Ticking runs of one spec and type opens them: "Do these runs agree?" for the same text, "How did the verdict change?" across versions, grouped by version for a mix. Other specs and types grey out. |
| `HistoryReload`, `HistoryLoaded`, `HistoryOld` | **Get another opinion on a past run.** Reloads the newest ticked text with its type, context and earlier opinions, with unasked models first. Runs saved before texts were kept explain how to make them reloadable. |
| `Combine`, `CombineBefore`, `CombineDone`, `Crisp` | **Consolidate findings.** An invitation under the opinions, then the crisp view: roast line, bottom line, what's working, the top three fixes with tick boxes, open questions with who to ask, and the next move. Click a line for its quote and citations. |

**Later change:** in the app, All runs became **All Roasts**, a side panel of checkboxes that drives one results area; reviewing a run shows only its results, and **+ New Roast** brings the input back. Get another opinion became **Load this text**. The History boards show the earlier design; the [spec's Later changes](../spec.md#later-changes) list what changed. See the [README](../../../README.md).

`canvas.json` places the boards on the canvas. The earlier V1 exploration is in [`../../v1/prototypes/02-second-opinion/`](../../v1/prototypes/02-second-opinion/).
