"""Product Roast Arena: the Streamlit screen.

    streamlit run app.py
"""

import os
import time
import typing

import streamlit as st
from dotenv import load_dotenv

from arena.artifacts import derive_name, load_custom_types, save_custom_type
from arena.llm import client_from_env, model_from_env
from arena.report import to_markdown
from arena.review import run_review
from arena.runlog import append_run
from arena.schemas import Context, Evidence, PriorityFit
from arena.stages import ARTIFACT_TYPES, stage_question

load_dotenv()
st.set_page_config(page_title="Product Roast Arena", layout="centered")

SEVERITY_COLOR = {"Critical": "red", "Major": "orange", "Minor": "gray", "No material concern": "green"}
VERDICT_COLOR = {"Proceed": "green", "Proceed with conditions": "orange", "Rework": "red"}
NOT_SET = "Not set"
OTHER = "Other…"

st.title("Product Roast Arena")
st.caption("Cross-functional review before engineering starts.")

# --- Input -------------------------------------------------------------------
def save_new_type():
    saved = save_custom_type(st.session_state.get("new_type", ""))
    if saved:
        st.session_state["artifact_type"] = saved
        st.session_state["new_type"] = ""


type_options = [*ARTIFACT_TYPES, *load_custom_types(), OTHER]
if "artifact_type" not in st.session_state:
    st.session_state["artifact_type"] = "Feature specification"
choice = st.selectbox("What are you reviewing?", type_options, key="artifact_type")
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

has_key = bool(os.environ.get("LLM_API_KEY"))
if not has_key:
    st.warning("Add your API key to the .env file (see .env.example), then restart the app.")
too_short = len(artifact_text.split()) < 20
run_clicked = st.button("Roast it", type="primary", disabled=not has_key or too_short or not artifact_type)
if too_short and artifact_text:
    st.caption("Paste at least a few sentences so the critics have something to review.")

# --- Run ---------------------------------------------------------------------
if run_clicked:
    context = Context(
        evidence=None if evidence == NOT_SET else evidence,
        priority_fit=None if fit == NOT_SET else fit,
    )
    model = model_from_env()
    with st.spinner("Four critics are reviewing it, then The Referee decides. About 20 seconds."):
        started = time.monotonic()
        run = run_review(client_from_env(), model, artifact_text, artifact_type, context)
        seconds = time.monotonic() - started
    name = derive_name(artifact_text, fallback=artifact_type)
    record = append_run(run, name, artifact_text, model, seconds=seconds)
    st.session_state["result"] = (run, name, model, seconds, record["run_id"])

# --- Results -----------------------------------------------------------------
if "result" in st.session_state:
    run, name, model, seconds, run_id = st.session_state["result"]
    st.divider()
    ref = run.referee
    with st.container(border=True):
        st.caption(f"VERDICT · {stage_question(run.artifact_type).upper()}")
        if ref and ref.status == "ok":
            v = ref.verdict
            st.markdown(f"## :{VERDICT_COLOR[run.verdict_shown]}[{run.verdict_shown}]")
            if run.rule_override:
                st.caption(f"The Referee said {v.verdict}; the rules changed it.")
            st.markdown(f"**Biggest tension.** {v.biggest_tension}")
            st.markdown("**Top fixes**\n" + "\n".join(f"{i}. {fix}" for i, fix in enumerate(v.top_fixes, 1)))
            st.markdown(f"**Next move.** {v.next_move}")
            st.markdown(f"**Unanswered question.** {v.unanswered_question}")
            if v.merged_issues:
                st.markdown("**Raised by more than one critic**\n" + "\n".join(
                    f"- {m.summary} ({', '.join(m.finding_ids)})" for m in v.merged_issues))
        else:
            st.error("The Referee did not answer, so there is no verdict. The critics' reviews are below.")
        for note in run.rule_notes:
            st.caption(f"Rule: {note}")
        st.caption(f"The Referee · {model}")

    cols = st.columns(2)
    for i, c in enumerate(run.critics):
        with cols[i % 2].container(border=True):
            if c.status != "ok":
                st.markdown(f"**{c.persona_id}**")
                st.error(f"Did not answer: {c.error}")
                continue
            r = c.review
            st.markdown(f"**{r.persona_name}** · {r.role}")
            st.markdown(f":{SEVERITY_COLOR[r.severity]}-badge[{r.severity}]")
            st.markdown(f"*{r.headline}*")
            for f in r.findings:
                st.markdown(f"`{f.id}` :gray-badge[{f.category}] :blue-badge[{f.evidence_class}]  \n{f.text}")
                if f.quote and not f.quote_not_found:
                    st.caption(f'Evidence: "{f.quote}"')
            if r.blocking_question:
                st.markdown(f"**Must answer:** {r.blocking_question}")

    st.download_button(
        "Download Markdown report",
        to_markdown(run, name, model),
        file_name="roast-report.md",
        mime="text/markdown",
    )
    ok = sum(c.status == "ok" for c in run.critics)
    st.caption(f"{ok} of {len(run.critics)} critics answered in {seconds:.0f}s · saved as {run_id} in runs.jsonl · findings are AI-generated, check before acting")
