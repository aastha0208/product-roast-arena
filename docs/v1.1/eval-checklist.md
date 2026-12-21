# Eval checklist

Start this once the Consolidate findings feature is settled.

## Finish V1.1
- [ ] Run GPT and Gemini live and confirm their replies pass the same validation and rules as Claude's ([spec](spec.md)).
- [ ] Measure how reliable the "fixes landed" check is on real edits.
- [ ] Try GPT or Gemini as the consolidation judge on the same runs and compare the results.

## Evaluation plan ([V1 spec](../v1/spec.md#evaluation-plan))
- [ ] Panel vs single prompt on more than the one audit-log example.
- [ ] Model vs model: the winning mode across 3 to 4 models.
- [ ] Mixed-model panel (only if the panel wins).
- [ ] Broaden to 5 to 10 specs, including strong specs that should get Proceed.
- [ ] Publish the results in `docs/v1/experiments/`.

## Housekeeping
- [ ] Tick the V1 acceptance boxes, or say in the README which ones V1 shipped without.
- [ ] Add a GitHub Actions workflow that runs the tests.
- [ ] Split `app.py` (778 lines) into smaller modules.

## After evals
- [ ] V1.2: combined report download.
- [ ] Optional: hosted demo (for example on Streamlit Community Cloud).
