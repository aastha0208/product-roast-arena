"""Product Roast Arena: the Streamlit screen.

    python -m streamlit run app.py
"""

import os
import time
import typing
from html import escape

import streamlit as st
from dotenv import load_dotenv

from arena.artifacts import derive_name, load_custom_types, save_custom_type
from arena.llm import client_from_env, model_from_env
from arena.report import to_markdown
from arena.review import run_review
from arena.runlog import append_run, runs_for
from arena.schemas import Context, Evidence, PriorityFit, ReviewRun
from arena.stages import ARTIFACT_TYPES, stage_question
from arena.ui_style import CSS, EVIDENCE, SEVERITY, VERDICT_COLOR, category_pill, pill

load_dotenv()
st.set_page_config(page_title="Product Roast Arena", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)

NOT_SET = "Not set"
OTHER = "Other…"
MODES = {"Panel (5 calls)": "panel", "Single prompt (1 call)": "single"}
SHOW_EXPERIMENT = True  # set False to hide the experiment panel from users


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# --- Header and input ----------------------------------------------------------
st.title("Product Roast Arena")
st.caption("Cross-functional review before engineering starts.")


def save_new_type() -> None:
    saved = save_custom_type(st.session_state.get("new_type", ""))
    if saved:
        st.session_state["artifact_type"] = saved
        st.session_state["new_type"] = ""


if "artifact_type" not in st.session_state:
    st.session_state["artifact_type"] = "Feature specification"
choice = st.selectbox("What are you reviewing?", [*ARTIFACT_TYPES, *load_custom_types(), OTHER], key="artifact_type")
artifact_type = choice
if choice == OTHER:
    c_new, c_save = st.columns([3, 1], vertical_alignment="bottom")
    artifact_type = c_new.text_input("Your own type", key="new_type", placeholder="e.g. Vendor evaluation").strip()
    c_save.button("Save", on_click=save_new_type, disabled=not artifact_type, help="Add it to the list for next time")

artifact_text = st.text_area("Paste it here", height=220, placeholder="Paste your idea, spec, pricing change or AI workflow.")

with st.expander("Optional context"):
    c1, c2 = st.columns(2)
    evidence = c1.selectbox("Why do you think this is needed?", [NOT_SET, *typing.get_args(Evidence)])
    fit = c2.selectbox("Fit with your current priority", [NOT_SET, *typing.get_args(PriorityFit)])

mode = MODES[st.session_state.get("mode_label") or "Panel (5 calls)"] if SHOW_EXPERIMENT else "panel"
has_key = bool(os.environ.get("LLM_API_KEY"))
if not has_key:
    st.warning("Add your API key to the .env file (see .env.example), then restart the app.")
too_short = len(artifact_text.split()) < 20
c_run, c_hint = st.columns([1, 3], vertical_alignment="center")
run_clicked = c_run.button("Roast it", type="primary", disabled=not has_key or too_short or not artifact_type)
c_hint.caption(
    "Paste at least a few sentences so the critics have something to review." if too_short and artifact_text
    else "About 20 seconds. Four critics review it, then a moderator decides." if mode == "panel"
    else "Experiment mode: one call writes all four reviews and the verdict."
)

# --- Run -----------------------------------------------------------------------
if run_clicked:
    context = Context(evidence=None if evidence == NOT_SET else evidence, priority_fit=None if fit == NOT_SET else fit)
    model = model_from_env()
    with st.spinner("The critics are reviewing it, then The Referee decides…"):
        started = time.monotonic()
        run = run_review(client_from_env(), model, artifact_text, artifact_type, context, mode=mode)
        seconds = time.monotonic() - started
    name = derive_name(artifact_text, fallback=artifact_type)
    record = append_run(run, name, artifact_text, model, seconds=seconds)
    st.session_state["result"] = (run, name, model, seconds, record["run_id"])


# --- Results -------------------------------------------------------------------
def show_verdict(run: ReviewRun, model: str) -> None:
    with st.container(key="verdict"):
        html(f'<div class="pra-eyebrow">Verdict · {escape(stage_question(run.artifact_type))}</div>')
        ref = run.referee
        if not (ref and ref.status == "ok"):
            st.error("The Referee did not answer, so there is no verdict. The critics' reviews are below.")
            return
        v = ref.verdict
        html(f'<div class="pra-verdict" style="color:{VERDICT_COLOR[run.verdict_shown]}">{escape(run.verdict_shown)}</div>')
        if run.rule_override:
            html(f'<div class="pra-small">The Referee said {escape(v.verdict)}; the rules changed it.</div>')
        left, right = st.columns(2, gap="large")
        left.markdown(f"**Biggest tension**  \n{v.biggest_tension}")
        left.markdown(f"**Next move**  \n{v.next_move}")
        right.markdown("**Top fixes**\n" + "\n".join(f"{i}. {fix}" for i, fix in enumerate(v.top_fixes, 1)))
        right.markdown(f"**Unanswered question**  \n{v.unanswered_question}")
        if v.merged_issues:
            st.markdown("**Raised by more than one critic**\n" + "\n".join(
                f"- {m.summary} ({', '.join(m.finding_ids)})" for m in v.merged_issues))
        for note in run.rule_notes:
            html(f'<div class="pra-small">Rule: {escape(note)}</div>')
        mode_note = "single prompt, one call" if run.mode == "single" else "The Referee"
        html(f'<div class="pra-small">Reviewed by {escape(model)} · {mode_note}</div>')


def show_critic(i: int, c) -> None:
    with st.container(key=f"critic-{i}"):
        if c.status != "ok":
            html(f'<div class="pra-critic-name">{escape(c.persona_id)}</div>')
            st.error(f"Did not answer: {c.error}")
            return
        r = c.review
        parts = [
            f'<div class="pra-critic-head"><div><div class="pra-critic-name">{escape(r.persona_name)}</div>'
            f'<div class="pra-role">{escape(r.role)}</div></div>{pill(r.severity, SEVERITY[r.severity])}</div>',
            f'<div class="pra-headline">{escape(r.headline)}</div>',
        ]
        for f in r.findings:
            quote = f'<div class="pra-quote">Evidence: “{escape(f.quote)}”</div>' if f.quote and not f.quote_not_found else ""
            parts.append(
                f'<div class="pra-finding"><div class="pra-meta"><span class="pra-id">{escape(f.id)}</span>'
                f"{category_pill(f.category)}{pill(f.evidence_class, EVIDENCE[f.evidence_class])}</div>"
                f"{escape(f.text)}{quote}</div>"
            )
        if r.blocking_question:
            parts.append(f'<div class="pra-must"><b>Must answer:</b> {escape(r.blocking_question)}</div>')
        html("".join(parts))


if "result" in st.session_state:
    run, name, model, seconds, run_id = st.session_state["result"]
    show_verdict(run, model)
    cols = st.columns(2)
    for i, c in enumerate(run.critics):
        with cols[i % 2]:
            show_critic(i, c)
    c_dl, c_info = st.columns([1, 2], vertical_alignment="center")
    c_dl.download_button("Download Markdown report", to_markdown(run, name, model, run_id), file_name=f"roast-report-{run_id}-{run.mode}.md", mime="text/markdown")
    ok = sum(c.status == "ok" for c in run.critics)
    c_info.caption(f"{ok} of {len(run.critics)} critics answered in {seconds:.0f}s · saved as {run_id} · findings are AI-generated, check before acting")

# --- Experiment ------------------------------------------------------------------
if SHOW_EXPERIMENT:
    st.write("")
    with st.container(key="experiment"):
        html('<div class="pra-exp-title">Experiment: Panel vs Single prompt</div>'
             '<div class="pra-exp-note">For testing the design. Normal users always get Panel.</div>')
        st.segmented_control("Mode for the next run", list(MODES), key="mode_label", default="Panel (5 calls)")
        runs = runs_for(artifact_text) if artifact_text.strip() else []
        if runs:
            st.markdown("**Runs on this text**")
            st.dataframe(
                [
                    {
                        "Run": r["run_id"],
                        "Mode": "Panel" if r["mode"] == "panel" else "Single prompt",
                        "Findings": r["finding_count"],
                        "Verdict": r["verdict_shown"] or "none",
                        "Time (s)": r["seconds"],
                    }
                    for r in reversed(runs)
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("No runs on this text yet. Run it in both modes to compare.")
