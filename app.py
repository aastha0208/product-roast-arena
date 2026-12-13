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
from arena.llm import client_from_env, model_from_env, model_label
from arena.report import to_markdown
from arena.review import run_review
from arena.runlog import append_run, runs_for
from arena.schemas import Context, Evidence, PriorityFit, ReviewRun
from arena.stages import ARTIFACT_TYPES, TYPE_HELP, stage_question
from arena.panel import PANEL
from arena.personas import load_persona
from arena.ui_style import (
    CSS,
    FLAME,
    NO_VERDICT_STYLE,
    VERDICT_STYLE,
    icon,
    persona_style,
    progress_html,
    severity_pill,
    tag,
)

load_dotenv()
st.set_page_config(page_title="Product Roast Arena", page_icon="🔥", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

NOT_SET = "Not set"
OTHER = "Other…"
DEEP_HELP = (
    "Off: a quick roast. One call plays all four critics and The Referee (about 10 seconds).\n\n"
    "On: a deep roast. Each critic reviews independently, then The Referee decides (about 20 seconds). "
    "Each lens stays sharper, especially the business one."
)


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# --- Header and input ----------------------------------------------------------
html(
    f'<div class="pra-hero"><div class="pra-mark">{FLAME}</div><div class="pra-hero-text">'
    '<h1 class="pra-title">Product Roast Arena</h1>'
    "<p class=\"pra-tagline\">Four AI critics roast your product idea so your customers don't have to.</p></div>"
    f'<span class="pra-chip">Reviewed by <b>{escape(model_label(model_from_env()))}</b></span></div>'
)


def save_new_type() -> None:
    saved = save_custom_type(st.session_state.get("new_type", ""))
    if saved:
        st.session_state["artifact_type"] = saved
        st.session_state["new_type"] = ""


if "artifact_type" not in st.session_state:
    st.session_state["artifact_type"] = "Specification"

with st.container(key="input"):
    with st.container(key="artifact_type_box"):
        choice = st.selectbox("What are you reviewing?", [*ARTIFACT_TYPES, *load_custom_types(), OTHER], key="artifact_type", help=TYPE_HELP)
    artifact_type = choice
    if choice == OTHER:
        c_new, c_save = st.columns([3, 1], vertical_alignment="bottom")
        artifact_type = c_new.text_input("Your own type", key="new_type", placeholder="e.g. Vendor evaluation").strip()
        c_save.button("Save", on_click=save_new_type, disabled=not artifact_type, help="Add it to the list for next time")

    artifact_text = st.text_area("Paste it here", height=200, placeholder="Paste your idea, spec, pricing change or AI workflow.")

    with st.expander("Optional context"):
        c1, c2 = st.columns(2)
        evidence = c1.selectbox("Why do you think this is needed?", [NOT_SET, *typing.get_args(Evidence)])
        fit = c2.selectbox("Fit with your current priority", [NOT_SET, *typing.get_args(PriorityFit)])

    has_key = bool(os.environ.get("LLM_API_KEY"))
    if not has_key:
        st.warning("Add your API key to the .env file (see .env.example), then restart the app.")
    too_short = len(artifact_text.split()) < 20
    c_run, c_deep, c_hint = st.columns([1, 1.3, 3], vertical_alignment="center")
    label = "Roast it again" if "result" in st.session_state else "Roast it"
    run_clicked = c_run.button(label, type="primary", disabled=not has_key or too_short or not artifact_type)
    deep = c_deep.toggle("Deep mode", key="deep", help=DEEP_HELP)
    mode = "panel" if deep else "single"
    c_hint.caption(
        "Paste at least a few sentences so the critics have something to review." if too_short and artifact_text
        else "Deep roast: each critic reviews independently, then The Referee decides." if deep
        else "Quick roast: four critics in one pass."
    )

# --- Run, with live progress ------------------------------------------------------
if run_clicked:
    context = Context(evidence=None if evidence == NOT_SET else evidence, priority_fit=None if fit == NOT_SET else fit)
    model = model_from_env()
    name = derive_name(artifact_text, fallback=artifact_type)
    names = {pid: load_persona(pid).name for pid in PANEL} | {"referee": "The Referee"}
    states = {pid: "busy" for pid in PANEL} | {"referee": "wait" if deep else "busy"}
    title = f"Roasting “{name}”…"
    subtitle = ("Deep roast · each critic reviews on their own, then The Referee decides." if deep
                else "Quick roast · one pass plays all four critics and The Referee.")
    box = st.empty()

    def draw() -> None:
        box.markdown(progress_html(title, subtitle, [(pid, names[pid], states[pid]) for pid in states]), unsafe_allow_html=True)

    def on_progress(who: str, state: str) -> None:
        states[who] = state
        draw()

    draw()
    started = time.monotonic()
    run = run_review(client_from_env(), model, artifact_text, artifact_type, context, mode=mode, on_progress=on_progress)
    seconds = time.monotonic() - started
    box.empty()
    record = append_run(run, name, artifact_text, model, seconds=seconds)
    st.session_state["result"] = (run, name, model, seconds, record["run_id"])
    st.rerun()  # redraw so the button says "Roast it again"


# --- Results -------------------------------------------------------------------
def verdict_html(run: ReviewRun, run_id: str) -> str:
    question = escape(stage_question(run.artifact_type))
    mode_name = "quick roast" if run.mode == "single" else "deep roast"
    ref = run.referee
    if not (ref and ref.status == "ok"):
        bg, border, fg = NO_VERDICT_STYLE
        return (f'<div class="pra-banner" style="background:{bg};border-color:{border}"><div class="pra-banner-left">'
                f'<span class="pra-eyebrow" style="color:{fg}">{question}</span>'
                f'<span class="pra-verdict" style="color:{fg};font-size:30px">No verdict</span></div>'
                '<div class="pra-banner-right">The Referee did not answer. The critics\' reviews are in the Critics tab.</div></div>')
    v = ref.verdict
    bg, border, fg = VERDICT_STYLE[run.verdict_shown]
    override = (f'<span class="pra-banner-note" style="color:{fg}">The Referee said {escape(v.verdict)}; the rules changed it.</span>'
                if run.rule_override else "")
    fixes = "".join(f'<div class="pra-fix"><span class="pra-num" style="background:{fg}">{i}</span><span>{escape(fix)}</span></div>'
                    for i, fix in enumerate(v.top_fixes, 1))
    return (
        f'<div class="pra-banner" style="background:{bg};border-color:{border}">'
        f'<div class="pra-banner-left"><span class="pra-eyebrow" style="color:{fg}">{question}</span>'
        f'<span class="pra-verdict" style="color:{fg}">{escape(run.verdict_shown)}</span>'
        f'<span class="pra-banner-note" style="color:{fg}">The Referee · {mode_name} · {escape(run_id)}</span>{override}</div>'
        f'<div class="pra-banner-right"><div><b>Biggest tension:</b> {escape(v.biggest_tension)}</div>'
        f'<div><b>Top fixes</b>{fixes}</div></div></div>'
    )


def scorecard_html(run: ReviewRun) -> str:
    tiles = []
    for c in run.critics:
        color, _ = persona_style(c.persona_id)
        if c.status == "ok":
            r = c.review
            n = len(r.findings)
            inner = (f'<span class="pra-tile-name" style="color:{color}">{escape(r.persona_name)}</span>'
                     f'{severity_pill(r.severity)}<span class="pra-tile-count">{n} finding{"" if n == 1 else "s"}</span>')
        else:
            inner = (f'<span class="pra-tile-name" style="color:{color}">{escape(c.persona_id)}</span>'
                     '<span class="pra-tile-count">Did not answer</span>')
        tiles.append(f'<div class="pra-tile" style="border-top-color:{color}">{inner}</div>')
    return f'<div class="pra-score">{"".join(tiles)}</div>'


def details_html(run: ReviewRun) -> str:
    ref = run.referee
    if not (ref and ref.status == "ok"):
        return ""
    v = ref.verdict
    merged = ""
    if v.merged_issues:
        items = "".join(f"<li>{escape(m.summary)} <span class=\"pra-id\">({escape(', '.join(m.finding_ids))})</span></li>"
                        for m in v.merged_issues)
        merged = f'<div style="grid-column:1/-1"><span class="pra-label">Raised by more than one critic</span><ul style="margin:6px 0 0">{items}</ul></div>'
    rules = "".join(f'<div class="pra-small" style="grid-column:1/-1">Rule: {escape(n)}</div>' for n in run.rule_notes)
    return (f'<div class="pra-boxes"><div><span class="pra-label">Next move</span><p>{escape(v.next_move)}</p></div>'
            f'<div><span class="pra-label">Must answer</span><p>{escape(v.unanswered_question)}</p></div>{merged}{rules}</div>')


def critic_html(c) -> str:
    color, tint = persona_style(c.persona_id)
    if c.status != "ok":
        return (f'<div class="pra-card" style="border-top-color:{color}"><div class="pra-card-name">{escape(c.persona_id)}</div>'
                f'<div class="pra-must">Did not answer: {escape(c.error or "unknown error")}</div></div>')
    r = c.review
    parts = [
        f'<div class="pra-card" style="border-top-color:{color}"><div class="pra-card-head">'
        f'<div class="pra-avatar" style="background:{tint}">{icon(c.persona_id)}</div>'
        f'<div style="flex:1;min-width:0"><div class="pra-card-name">{escape(r.persona_name)}</div>'
        f'<div class="pra-role">{escape(r.role)}</div></div>{severity_pill(r.severity)}</div>'
    ]
    if r.roast_line:
        parts.append(f'<p class="pra-roast" style="color:{color}">“{escape(r.roast_line)}”</p>')
    parts.append(f'<div class="pra-headline">{escape(r.headline)}</div>')
    for f in r.findings:
        quote = f'<div class="pra-quote">Evidence: “{escape(f.quote)}”</div>' if f.quote and not f.quote_not_found else ""
        parts.append(
            f'<div class="pra-finding"><div class="pra-meta"><span class="pra-id">{escape(f.id)}</span>'
            f"{tag(f.category)}{tag(f.evidence_class)}</div>{escape(f.text)}{quote}</div>"
        )
    if r.blocking_question:
        parts.append(f'<div class="pra-must"><b>Must answer:</b> {escape(r.blocking_question)}</div>')
    parts.append("</div>")
    return "".join(parts)


if "result" in st.session_state:
    run, name, model, seconds, run_id = st.session_state["result"]
    st.write("")
    tab_verdict, tab_critics, tab_report = st.tabs(["Verdict", "Critics", "Report"])
    with tab_verdict:
        html(verdict_html(run, run_id))
        html(scorecard_html(run))
        html(details_html(run))
        ok = sum(c.status == "ok" for c in run.critics)
        st.caption(f"{ok} of {len(run.critics)} critics answered in {seconds:.0f}s · reviewed by {model_label(model)} · "
                   "findings are AI-generated, check before acting")
    with tab_critics:
        cols = st.columns(2)
        for i, c in enumerate(run.critics):
            with cols[i % 2]:
                html(critic_html(c))
    with tab_report:
        report = to_markdown(run, name, model, run_id)
        st.download_button("Download report", report, file_name=f"roast-report-{run_id}-{run.mode}.md", mime="text/markdown")
        st.code(report, language="markdown", wrap_lines=True)

# --- Your runs on this text -------------------------------------------------------
runs = runs_for(artifact_text) if artifact_text.strip() else []
if runs:
    st.write("")
    with st.container(key="runs"):
        html('<div class="pra-runs-title">Your runs on this text</div>'
             '<div class="pra-runs-note">Run it with Deep mode off and on to compare.</div>')
        st.dataframe(
            [
                {
                    "Run": r["run_id"],
                    "Mode": "Deep" if r["mode"] == "panel" else "Quick",
                    "Findings": r["finding_count"],
                    "Verdict": r["verdict_shown"] or "none",
                    "Time (s)": r["seconds"],
                }
                for r in reversed(runs)
            ],
            hide_index=True,
            width="stretch",
        )
