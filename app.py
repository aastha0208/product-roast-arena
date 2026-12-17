"""Product Roast Arena: the Streamlit screen.

    python -m streamlit run app.py
"""

import csv
import re
import io
import time
import typing
from html import escape

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from arena.artifacts import derive_name, load_custom_types, save_custom_type
from arena import consolidate as cons
from arena import history as hist
from arena import opinions as op
from arena.llm import model_label
from arena.models import client_for, display_name, id_for, load_judge, load_models
from arena.report import to_markdown
from arena.review import run_review
from arena.runlog import all_runs, append_run, local_time, runs_for, session_id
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

MODELS = load_models()
BY_ID = {m.id: m for m in MODELS}
JUDGE = load_judge(MODELS)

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


def ask_to_consolidate(where: str) -> None:
    st.session_state["consolidate_now"] = where  # "live" (the panel at the top) or "past" (All runs)


# --- Header and input ----------------------------------------------------------
html(
    f'<div class="pra-hero"><div class="pra-mark">{FLAME}</div><div class="pra-hero-text">'
    '<h1 class="pra-title">Product Roast Arena</h1>'
    "<p class=\"pra-tagline\">Four AI critics roast you so your customers don't have to.</p></div></div>"
)


def save_new_type() -> None:
    saved = save_custom_type(st.session_state.get("new_type", ""))
    if saved:
        st.session_state["artifact_type"] = saved
        st.session_state["new_type"] = ""


if "artifact_type" not in st.session_state:
    st.session_state["artifact_type"] = "Specification"

with st.container(key="input"):
    # Blocks that appear and disappear each get a fixed slot (a keyed container), so that while a roast runs
    # Streamlit never shows faded copies of the previous screen in shifted positions.
    with st.container(key="slot_loaded"):
        if ss_note := st.session_state.pop("loaded_note", None):
            st.success(ss_note, icon="✅")
            st.iframe("<script>const m = window.parent.document.querySelector('[data-testid=\"stMain\"]')"
                      " || window.parent.document.documentElement; m.scrollTo({top: 0, behavior: 'smooth'});</script>",
                      height=1)
    with st.container(key="artifact_type_box"):
        choice = st.selectbox("What are you reviewing?", [*ARTIFACT_TYPES, *load_custom_types(), OTHER], key="artifact_type", help=TYPE_HELP)
    artifact_type = choice
    with st.container(key="slot_own_type"):
        if choice == OTHER:
            c_new, c_save = st.columns([3, 1], vertical_alignment="bottom")
            artifact_type = c_new.text_input("Your own type", key="new_type", placeholder="e.g. Vendor evaluation").strip()
            c_save.button("Save", on_click=save_new_type, disabled=not artifact_type, help="Add it to the list for next time")

    artifact_text = st.text_area("Paste it here", height=200, key="artifact_text",
                                 placeholder="Paste your idea, spec, pricing change or AI workflow.")

    with st.expander("Optional context"):
        c1, c2 = st.columns(2)
        evidence = c1.selectbox("Why do you think this is needed?", [NOT_SET, *typing.get_args(Evidence)], key="evidence")
        fit = c2.selectbox("Fit with your current priority", [NOT_SET, *typing.get_args(PriorityFit)], key="fit")

    # Opinions belong to one text and type. Editing either makes them stale.
    ss = st.session_state
    ss.setdefault("opinions", {})  # model id -> {"run", "name", "model", "seconds", "run_id"}
    ss.setdefault("picked", MODELS[0].id)
    opinions: dict = ss["opinions"]
    edited = bool(opinions) and ss.get("opinion_key") != (artifact_text, artifact_type)
    answered = set(opinions)
    order = op.model_order([m.id for m in MODELS], answered, edited)

    too_short = len(artifact_text.split()) < 20
    with st.container(key="slot_controls"):
        c_run, c_deep, c_label, c_model, _ = st.columns([1.5, 1.05, 0.45, 1.7, 1.8], vertical_alignment="center")
        pick_key = "model_pick_" + "-".join(order)  # a new list order is a new widget; keep the last pick

        def keep_pick() -> None:
            ss["picked"] = ss[pick_key]

        c_label.markdown("**Model**")
        picked = c_model.selectbox(
            "Model", order, index=order.index(ss["picked"]) if ss["picked"] in order else 0, key=pick_key,
            format_func=lambda i: op.option_label(BY_ID[i].name, i in answered, edited, BY_ID[i].available(), BY_ID[i].needs),
            on_change=keep_pick, label_visibility="collapsed",
        )
        ss["picked"] = picked
        choice = BY_ID[picked]
        picked_answered = picked in answered and not edited
        label = op.button_label(bool(opinions), edited, picked_answered, choice.name)
        run_clicked = c_run.button(label, type="primary", disabled=too_short or not artifact_type or not choice.available())
        deep = c_deep.toggle("Deep mode", key="deep", help=DEEP_HELP)
        mode = "panel" if deep else "single"

    with st.container(key="slot_notes"):
        if too_short and artifact_text:
            st.caption("Paste at least a few sentences so the critics have something to review.")
        else:
            st.caption(op.cost_line(choice.name, deep, None if choice.provider == "anthropic" else choice.via, picked_answered))
        if not choice.available():
            if choice.provider == "anthropic":
                st.warning("Add your API key to the .env file (see .env.example), then restart the app.")
            else:
                st.info(f"To ask {choice.name}, add {choice.key_name} to your .env file (see the README), then restart the app.")
        unasked = [m for m in MODELS if m.id not in answered]
        if op.show_hint(bool(opinions), edited, picked_answered, bool(unasked)):
            if any(m.available() for m in unasked):
                hint = "Pick another model in the list to compare."
            else:  # nobody else can answer until a key is added
                keys = " or ".join(dict.fromkeys(m.needs for m in unasked))
                names = " and ".join(m.name for m in unasked)
                hint = f"Add your {keys} to compare with {names} (see the README)."
            html(f'<div class="pra-hint"><b>Want another opinion?</b> {escape(hint)}</div>')
        if edited and not run_clicked:
            html('<div class="pra-note">You changed the text. The opinions below were for the previous text. '
                 "They're still in your run history.</div>")

progress_box = st.empty()  # the live progress card, filled when a roast runs (end of script)


# --- Results -------------------------------------------------------------------
def verdict_html(run: ReviewRun, run_id: str, model_name: str) -> str:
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
        f'<span class="pra-banner-note" style="color:{fg}">The Referee · {escape(model_name)} · {mode_name} · {escape(run_id)}</span>{override}</div>'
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


def critic_html(c, focused: bool = False) -> str:
    color, tint = persona_style(c.persona_id)
    if c.status != "ok":
        return (f'<div class="pra-card" style="border-top-color:{color}"><div class="pra-card-name">{escape(c.persona_id)}</div>'
                f'<div class="pra-must">Did not answer: {escape(c.error or "unknown error")}</div></div>')
    r = c.review
    parts = [
        f'<div class="pra-card{" pra-focus" if focused else ""}" style="border-top-color:{color}"><div class="pra-card-head">'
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


def strip_html(cards_in: list[tuple[str, ReviewRun | None]], title: str = "Do the models agree?") -> str:
    """The agreement panel: one card per opinion (None = still roasting), a summary and the split note."""
    verdicts, tensions, cards = {}, {}, []
    for name, run in cards_in:
        if run is None:
            cards.append(f'<div class="pra-op pra-op-running"><span class="pra-op-name">{escape(name)}</span>'
                         '<span class="pra-op-verdict pra-busy">Roasting…</span></div>')
            continue
        verdict = op.verdict_of(run)
        verdicts[name] = verdict
        if verdict is None:
            cards.append(f'<div class="pra-op"><span class="pra-op-name">{escape(name)}</span>'
                         '<span class="pra-op-verdict" style="color:#475467">Did not answer</span></div>')
            continue
        tensions[name] = run.referee.verdict.biggest_tension
        bg, border, fg = VERDICT_STYLE[verdict]
        gist = run.referee.verdict.next_move
        cards.append(f'<div class="pra-op" style="background:{bg};border-color:{border}"><span class="pra-op-name">{escape(name)}</span>'
                     f'<span class="pra-op-verdict" style="color:{fg}">{escape(verdict)}</span>'
                     f'<span class="pra-op-gist">{escape(gist)}</span></div>')
    note = op.split_note(verdicts, tensions)
    note_html = f'<div class="pra-split"><b>Where they split:</b> {escape(note)}</div>' if note else ""
    return (f'<div class="pra-strip"><div class="pra-strip-head"><span class="pra-label">{escape(title)}</span>'
            f'<b>{escape(op.agreement_summary(verdicts))}</b></div><div class="pra-ops">{"".join(cards)}</div>'
            f'{note_html}</div>')


TILE_COLOR = {"buyer": "green", "engineer": "blue", "user": "violet", "gatekeeper": "red"}
SEVERITY_BADGE = {"Critical": "red", "Major": "orange", "Minor": "blue", "No material concern": "green"}


def open_critic(mid: str, persona_id: str) -> None:
    """A tile click: open this model's Critics tab with that critic first."""
    st.session_state[f"inner_{mid}"] = "Critics"
    st.session_state["focus"] = (mid, persona_id)


def scorecard_tiles(mid: str, run: ReviewRun) -> None:
    """Four clickable tiles, one per critic."""
    for col, c in zip(st.columns(len(run.critics)), run.critics):
        color = TILE_COLOR.get(c.persona_id, "gray")
        if c.status == "ok":
            r = c.review
            n = len(r.findings)
            badge = SEVERITY_BADGE.get(r.severity, "gray")
            label = (f":{color}[**{r.persona_name}**]  \n:{badge}-background[{r.severity}]  \n"
                     f"{n} finding{'' if n == 1 else 's'} · See details →")
        else:
            label = f":{color}[**{load_persona(c.persona_id).name}**]  \nDid not answer  \nSee details →"
        with col.container(key=f"tile_{mid}_{c.persona_id}"):
            st.button(label, key=f"tilebtn_{mid}_{c.persona_id}", on_click=open_critic, args=(mid, c.persona_id),
                      width="stretch", help="Open this critic's findings")


def show_opinion(mid: str, entry: dict, model_name: str) -> None:
    """One opinion's results: the same Verdict, Critics and Report views as V1."""
    run, name, model, seconds, run_id = entry["run"], entry["name"], entry["model"], entry["seconds"], entry["run_id"]
    with st.container(key=f"view_{mid}"):
        tab_verdict, tab_critics, tab_report = st.tabs(["Verdict", "Critics", "Report"], key=f"inner_{mid}", on_change="rerun")
        with tab_verdict:
            html(verdict_html(run, run_id, model_name))
            scorecard_tiles(mid, run)
            html(details_html(run))
            ok = sum(c.status == "ok" for c in run.critics)
            st.caption(f"{ok} of {len(run.critics)} critics answered in {seconds:.0f}s · reviewed by {model_name} "
                       f"({model_label(model)}) · findings are AI-generated, check before acting")
        with tab_critics:
            cols = st.columns(2)
            focus = st.session_state.get("focus")
            first = focus[1] if focus and focus[0] == mid else None
            ordered = sorted(run.critics, key=lambda c: c.persona_id != first)  # the clicked critic first
            for i, c in enumerate(ordered):
                with cols[i % 2]:
                    html(critic_html(c, focused=c.persona_id == first))
        with tab_report:
            report = to_markdown(run, name, model, run_id)
            st.download_button("Download report", report, key=f"dl_{mid}",
                               file_name=f"roast-report-{run_id}-{mid}-{run.mode}.md", mime="text/markdown")
            st.code(report, language="markdown", wrap_lines=True)


# --- Consolidate findings -------------------------------------------------------------
TAGS = {"good": ("#ecfdf3", "#067647"), "fix": ("#fef3f2", "#b42318"), "one": ("#eff4ff", "#1d4ed8"),
        "ask": ("#f4f3ff", "#5925dc"), "open": ("#fff6ed", "#c4320a")}


def model_name(mid: str) -> str:
    return BY_ID[mid].name if mid in BY_ID else mid


def cite_text(cites: list) -> str:
    return " · ".join(f"{model_name(c.model)} {c.finding_id}" for c in cites)


def tag_html(text: str, kind: str) -> str:
    bg, fg = TAGS[kind]
    return f'<span class="pra-tag" style="background:{bg};color:{fg}">{escape(text)}</span>'


def detail_row(text: str, tags: str, more: str, extra: str = "") -> str:
    """One line; click it to open its quote and citations."""
    return (f'<details class="pra-row"><summary><span class="pra-rtext">{escape(text)}</span>{extra}{tags}</summary>'
            f'<div class="pra-rmore">{more}</div></details>')


def sources_html(quote: str | None, cites: list) -> str:
    q = f'<div class="pra-cquote">“{escape(quote)}”</div>' if quote else ""
    return f'{q}<code>{escape(cite_text(cites))}</code>'


def issue_tag(issue, total: int) -> str:
    return f"{len(issue.models)} of {total}" if issue.section != "one" else model_name(issue.models[0])


def md_safe(text: str) -> str:
    return re.sub(r"([\\`*_\[\]#<>|~$])", r"\\\1", text)


def show_consolidation(c: cons.Consolidation, where: str, versions: dict[str, int]) -> None:
    """The crisp view: bottom line, what's working, the top three fixes (ticked as you go), open questions, next move."""
    total = len(c.run_ids)
    names = ", ".join(model_name(m) for m in c.run_ids)
    verdict = c.majority_verdict()
    agree = sum(1 for v in c.verdicts.values() if v == verdict)
    sub = (f"{agree} of {total} {'model says' if agree == 1 else 'models say'} {verdict} · " if verdict else "") + \
        f"{c.finding_count} findings → {len(c.issues)} {'point' if len(c.issues) == 1 else 'points'}"
    with st.container(key=f"crisp_{where}"):
        roast = f'<div class="pra-roast">“{escape(c.roast_line)}”</div>' if c.roast_line else ""
        progress = ""
        if c.progress:
            landed, still = len(c.progress.landed), len(c.progress.still_open)
            new = sum(1 for i in c.issues if not i.carried)
            label = f"V{versions[c.progress.session_id]}" if c.progress.session_id in versions else "the earlier version"
            progress = (f'<div class="pra-progress"><b>Since {label}:</b> ✓ {landed} of {landed + still} fixes landed'
                        f' · {still} still open · {new} new</div>')
        warnings = "".join(f'<div class="pra-cwarn">⚠ {escape(w)}</div>' for w in c.warnings)
        html(f'<div class="pra-label">Consolidated · {escape(names)}</div>{roast}'
             f'<div class="pra-bottom">{escape(c.bottom_line())}</div><div class="pra-cnote">{escape(sub)}</div>'
             f'{progress}{warnings}')

        good = c.agreed_strengths()
        if good:
            rows = "".join(detail_row(x.summary, tag_html(f"{len(x.models)} of {total}", "good"),
                                      sources_html(x.quote, x.cites)) for x in good)
            html(f'<div class="pra-sec"><i style="background:#ecfdf3;color:#067647">✓</i><b>What\'s working</b>'
                 f'<span>two or more models agree</span></div>{rows}')

        fixes = c.fixes()
        done = cons.ticked(c.key)

        def tick_box(issue, n: int) -> None:
            tags = f" :{'red' if issue.section != 'one' else 'blue'}-background[{issue_tag(issue, total)}]"
            if c.progress:
                tags += " :orange-background[still open]" if issue.carried else " :gray-background[new]"
            st.checkbox(md_safe(issue.summary) + tags, value=issue.summary in done, key=f"tick_{where}_{c.key}_{n}",
                        help=(f"“{issue.quote}”  \n" if issue.quote else "") + cite_text(issue.cites),
                        on_change=lambda i=issue, k=f"tick_{where}_{c.key}_{n}": cons.set_ticked(c.key, i.summary, ss[k]))

        ticked_count = sum(1 for i in fixes if i.summary in done)
        top_title = "If you fix only three things" if len(fixes) > 3 else "What to fix"
        html(f'<div class="pra-sec"><i style="background:#fef3f2;color:#b42318">!</i><b>{top_title}</b>'
             f'<span>{ticked_count} of {len(fixes)} ticked · hover the ? for sources</span></div>')
        for n, issue in enumerate(fixes[:3]):
            tick_box(issue, n)
        if len(fixes) > 3:
            with st.expander(f"Show all {len(fixes)} fixes"):
                for n, issue in enumerate(fixes[3:], start=3):
                    if issue.section == "one" and (n == 3 or fixes[n - 1].section != "one"):
                        st.caption("Worth a look: raised by one model only")
                    tick_box(issue, n)

        if c.questions:
            rows = []
            for q in c.questions:
                tag = ("models split" if q.sides else f"{q.asked_by} critics asked" if q.asked_by > 1 else "1 critic asked")
                more = "".join(f"<div><b>{escape(model_name(x.model))} ({escape(x.finding_id)}):</b> {escape(x.says)}</div>"
                               for x in q.sides) or sources_html(None, q.cites)
                ask = f'<span class="pra-ask">→ {escape(q.ask)}</span>' if q.ask else ""
                rows.append(detail_row(q.question, tag_html(tag, "ask"), more, ask))
            html('<div class="pra-sec"><i style="background:#f4f3ff;color:#5925dc">?</i><b>Open questions</b>'
                 f'<span>decide before building</span></div>{"".join(rows)}')
        html(f'<div class="pra-cnext"><div>Next move</div><p>{escape(c.next_move)}</p></div>'
             f'<div class="pra-cfoot">Click a line or hover the ? for sources. Judged blind: models shown as letters. '
             f'Every citation checked. Written by {escape(model_label(c.judge_model))}.</div>')


def consolidate_entry(n: int, where: str, extra: str = "") -> None:
    """The invitation to consolidate, shown under the opinions."""
    with st.container(key=f"cons_entry_{where}", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        html(f'<div class="pra-entry"><b>See all {n} opinions as one list</b>'
             f"<span>What's working, what to fix, and open questions. Every point cited.{escape(extra)}</span></div>")
        with st.container(width="content"):
            st.button("Consolidate findings", key=f"consolidate_{where}", type="primary", disabled=not JUDGE.available(),
                      on_click=ask_to_consolidate, args=(where,))
            st.caption(f"1 call with {JUDGE.name} · about 20 seconds")


cons_target = None  # (runs, run_ids, box) to consolidate at the end of the script, when asked from the top
cons_target_past = None  # the same, when asked from All runs



running = picked if run_clicked else None
shown = {} if (run_clicked and edited) else opinions  # a fresh start hides the old opinions
if shown or running:
    st.write("")
    with st.container(key="stale" if edited and not run_clicked else "fresh"):
        html(strip_html([(m.name, None if m.id == running else shown[m.id]["run"])
                          for m in MODELS if m.id in shown or m.id == running]))
        ids = [m.id for m in MODELS if m.id in shown]
        with st.container(key="slot_consolidate"):
            if len(ids) >= 2 and not running and not edited:
                run_ids = {mid: shown[mid]["run_id"] for mid in ids}
                saved = cons.find(run_ids)
                if saved:
                    show_consolidation(saved, "live", hist.version_numbers(all_runs()))
                else:
                    consolidate_entry(len(ids), "live")
                    if ss.get("consolidate_where") != "past" and (err := ss.pop("cons_error", None)):
                        st.error(f"Consolidating did not work: {err}")
                    cons_box = st.empty()
                    meta = {"session_id": session_id(artifact_text), "artifact_name": shown[ids[0]]["name"],
                            "artifact_type": artifact_type}
                    cons_target = ({mid: shown[mid]["run"] for mid in ids}, run_ids, cons_box, meta)
        if ids:
            active = ss.get("active") if ss.get("active") in ids else ids[0]
            with st.container(key="models"):
                tabs = st.tabs([BY_ID[i].name for i in ids], default=BY_ID[active].name, key=f"models_{ss.get('version', 0)}")
                for mid, tab in zip(ids, tabs):
                    with tab:
                        show_opinion(mid, shown[mid], BY_ID[mid].name)

# --- Your runs on this text -------------------------------------------------------
def run_model(r: dict) -> str:
    models = r.get("models") or {}
    return display_name(models.get("referee") or next(iter(models.values()), ""), MODELS)


def run_row(r: dict) -> dict:
    return {
        "Run": r.get("run_id", ""),
        "Model": run_model(r),
        "Mode": "Deep" if r.get("mode") == "panel" else "Quick",
        "Findings": r.get("finding_count", 0),
        "Verdict": r.get("verdict_shown") or "none",
        "Time (s)": r.get("seconds", 0),
    }


runs = runs_for(artifact_text) if artifact_text.strip() else []
if runs:
    st.write("")
    with st.container(key="runs"):
        html('<div class="pra-runs-title">Your runs on this text</div>'
             '<div class="pra-runs-note">Every model and mode you have tried on this exact text.</div>')
        st.dataframe([run_row(r) for r in reversed(runs)], hide_index=True, width="stretch")

# --- All runs ------------------------------------------------------------------------
def op_card(name: str, verdict: str | None, gist: str) -> str:
    if not verdict:
        return (f'<div class="pra-op"><span class="pra-op-name">{escape(name)}</span>'
                '<span class="pra-op-verdict" style="color:#475467">Did not answer</span></div>')
    bg, border, fg = VERDICT_STYLE[verdict]
    return (f'<div class="pra-op" style="background:{bg};border-color:{border}"><span class="pra-op-name">{escape(name)}</span>'
            f'<span class="pra-op-verdict" style="color:{fg}">{escape(verdict)}</span>'
            f'<span class="pra-op-gist">{escape(gist)}</span></div>')


TONE_COLOR = {"better": "#067647", "worse": "#b42318"}


def comparison_html(cmp: dict, runs_by_id: dict) -> str:
    """The panel above opened past runs: one group per version (or one plain row for the same text)."""
    parts = []
    for i, (group_label, cards, summary) in enumerate(cmp["groups"]):
        body = "".join(op_card(name, r.get("verdict_shown"), gist_of(runs_by_id[r["run_id"]])) for name, r in cards)
        if group_label is None:
            parts.append(f'<div class="pra-ops">{body}</div>')
            continue
        if i:
            parts.append('<div class="pra-arrow">→</div>')
        parts.append(f'<div class="pra-version"><div class="pra-version-head"><b>{escape(group_label)}</b>'
                     f'<span>{escape(summary)}</span></div><div class="pra-ops">{body}</div></div>')
    flow = "".join(parts) if cmp["groups"][0][0] is None else f'<div class="pra-versions">{"".join(parts)}</div>'
    color = TONE_COLOR.get(cmp["tone"], "#1d2433")
    plain = cmp["groups"][0][0] is not None
    note = (f'<div class="pra-split{" pra-split-plain" if plain else ""}"><b>{escape(cmp["note_lead"])}</b> '
            f'{escape(cmp["note"])}</div>') if cmp["note"] else ""
    return (f'<div class="pra-strip"><div class="pra-strip-head"><span class="pra-label">{escape(cmp["title"])}</span>'
            f'<b style="color:{color}">{escape(cmp["headline"])}</b></div>{flow}{note}</div>')


def gist_of(run: ReviewRun | None) -> str:
    return run.referee.verdict.next_move if run and run.referee and run.referee.status == "ok" else ""


def reload_text(r: dict) -> None:
    """'Get another opinion': put a past text back in the arena with its type, context and earlier opinions."""
    history_now = all_runs()
    session, kind = r.get("session_id"), r.get("artifact_type", "")
    text = hist.saved_text(session, history_now)
    if not text:
        return
    types = [*ARTIFACT_TYPES, *load_custom_types()]
    ss["artifact_text"] = text
    if kind in types:
        ss["artifact_type"] = kind
    else:  # a type no longer in the list: offer it as your own type
        ss["artifact_type"], ss["new_type"] = OTHER, kind
    context = r.get("context") or {}
    ss["evidence"] = context.get("evidence") or NOT_SET
    ss["fit"] = context.get("priority_fit") or NOT_SET
    latest = hist.latest_per_model(history_now, session, kind,
                                   lambda x: id_for((x.get("models") or {}).get("referee") or "", MODELS))
    restored = {}
    for mid, x in latest.items():
        try:
            restored[mid] = {"run": ReviewRun.model_validate(x["run"]), "name": x.get("artifact_name", ""),
                             "model": (x.get("models") or {}).get("referee", ""), "seconds": x.get("seconds", 0),
                             "run_id": x["run_id"]}
        except Exception:
            continue
    ss["opinions"] = restored
    ss["opinion_key"] = (text, kind)
    unasked = [m.id for m in MODELS if m.id not in restored]
    ss["picked"] = unasked[0] if unasked else MODELS[0].id
    ss["active"] = next(reversed(restored), None) if restored else None
    ss["version"] = ss.get("version", 0) + 1
    version = hist.version_numbers(history_now).get(session)
    n = len(restored)
    ss["loaded_note"] = (f"Loaded V{version} of {r.get('artifact_name', 'your text')} ({kind}), with {n} earlier "
                         f"{'opinion' if n == 1 else 'opinions'}. Pick a model to add another.")


def clear_history_pick() -> None:
    ss["hist_ver"] = ss.get("hist_ver", 0) + 1
    ss["hist_default"], ss["hist_lock"] = [], None


history = all_runs()
if history:
    texts = len({r.get("session_id") for r in history})
    newest_first = list(reversed(history))
    rows = [
        {"Date": local_time(r.get("timestamp", "")), "Name": r.get("artifact_name", ""),
         "Type": r.get("artifact_type", "")} | run_row(r) | {"Text ID": r.get("session_id", "")}
        for r in newest_first
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

    # Which runs are ticked, and which spec and type they lock the table to.
    table_key = f"all_runs_table_{len(history)}_{ss.get('hist_ver', 0)}"
    state = ss.get(table_key)
    ticked_rows = sorted(state.selection.rows) if state is not None else list(ss.get("hist_default", []))
    lock = hist.choose_lock([newest_first[i] for i in ticked_rows], ss.get("hist_lock"))
    ss["hist_lock"] = lock
    allowed = [i for i in ticked_rows if hist.spec_of(newest_first[i]) == lock]
    if len(allowed) < len(ticked_rows):  # untick runs of another spec or type, and say why
        left_out = [newest_first[i] for i in ticked_rows if i not in allowed]
        same_name = all(r.get("artifact_name") == lock[0] for r in left_out)
        ss["hist_msg"] = (f"{', '.join(r['run_id'] for r in left_out)} left out: "
                          + ("roasted as a different type, so judged against a different bar."
                             if same_name else "a different spec, so it can't be compared fairly."))
        ss["hist_default"], ss["hist_ver"] = allowed, ss.get("hist_ver", 0) + 1
        st.rerun()

    st.write("")
    with st.expander(f"All runs · {len(history)} {'run' if len(history) == 1 else 'runs'} on "
                     f"{texts} {'text' if texts == 1 else 'texts'}", key="all_runs", on_change="rerun"):
        html('<div class="pra-runs-note">Everything you have roasted, newest first. Tick runs of the same spec '
             'and type to open and compare them below. Runs with the same Text ID were on exactly the same text.</div>')
        if lock:
            c_note, c_clear = st.columns([6, 1], vertical_alignment="center")
            c_note.markdown(f'<div class="pra-lock">Comparing runs of <b>{escape(lock[0])}</b> ({escape(lock[1])}). '
                            'Runs of other specs or types are greyed out, because they can\'t be compared fairly.</div>',
                            unsafe_allow_html=True)
            c_clear.button("Clear", key="hist_clear", on_click=clear_history_pick, width="stretch")
        if ss.get("hist_msg"):
            st.info(ss.pop("hist_msg"))

        def grey_other_specs(row):
            other = lock is not None and hist.spec_of(newest_first[row.name]) != lock
            return ["color: #b3b8c2" if other else ""] * len(row)

        frame = pd.DataFrame(rows)
        st.dataframe(frame.style.apply(grey_other_specs, axis=1).format({"Time (s)": "{:.1f}"}), hide_index=True, width="stretch",
                     on_select="rerun", selection_mode="multi-row", key=table_key,
                     selection_default={"selection": {"rows": list(ss.get("hist_default", []))}})
        # "Get another opinion" reloads the newest ticked text into the arena.
        newest = newest_first[min(allowed)] if allowed else None
        can_reload = bool(newest and hist.saved_text(newest.get("session_id"), history))
        several = len({newest_first[i].get("session_id") for i in allowed}) > 1
        version_no = hist.version_numbers(history).get(newest.get("session_id")) if newest else None
        with st.container(horizontal=True, vertical_alignment="center", key="hist_buttons"):
            st.button("Get another opinion",
                      type="primary", key="hist_reload", disabled=not can_reload, width="content",
                      on_click=reload_text, args=(newest,) if newest else ())
            st.download_button("Download as CSV", buffer.getvalue(), file_name="roast-runs.csv",
                               mime="text/csv", key="dl_all_runs", width="content")
        if not newest:
            help_text = "Tick a run to reload its text."
        elif not can_reload:
            help_text = "This run was saved before texts were kept. Roast the same text once, and it can be reloaded."
        elif several:
            help_text = f"Loads the newest version you ticked (V{version_no}), back at the top."
        else:
            help_text = "Puts this text back at the top with its earlier opinions."
        st.caption(help_text)

        opened = [newest_first[i] for i in reversed(allowed)]  # oldest first
        past = {}
        for r in opened:
            try:
                past[r["run_id"]] = ReviewRun.model_validate(r["run"])
            except Exception:
                st.warning(f"Run {r.get('run_id', '?')} could not be opened. Its saved data is incomplete.")
        opened = [r for r in opened if r["run_id"] in past]
        if opened:
            versions = hist.version_numbers(history)
            many_texts = len({r.get("session_id") for r in opened}) > 1

            def label(r: dict) -> str:
                mode = "Deep" if r.get("mode") == "panel" else "Quick"
                prefix = f"V{versions.get(r.get('session_id'), '?')} · " if many_texts else ""
                return f"{prefix}{run_model(r)} · {mode} · {r['run_id']}"

            def tension(r: dict) -> str:
                run = past[r["run_id"]]
                return run.referee.verdict.biggest_tension if run.referee and run.referee.status == "ok" else ""

            cmp = hist.compare(opened, versions, label, tension)
            st.write("")
            html(comparison_html(cmp, past))
            per_model = {}
            for r in opened:  # oldest first, so the latest run per model wins
                models_used = r.get("models") or {}
                mid = id_for(models_used.get("referee") or next(iter(models_used.values()), ""), MODELS)
                if mid:
                    per_model[mid] = r
            if many_texts:  # merging findings about different versions would mix fixed and unfixed issues
                st.caption("Consolidate findings works on runs of exactly the same text. These runs are on different "
                           "versions, so tick runs that share one Text ID.")
            elif len(per_model) < 2:
                st.caption("To consolidate findings, tick runs from at least two different models on this text.")
            else:
                past_ids = {m.id: per_model[m.id]["run_id"] for m in MODELS if m.id in per_model}
                with st.container(key="slot_consolidate_past"):
                    saved = cons.find(past_ids)
                    if saved:
                        show_consolidation(saved, "past", hist.version_numbers(history))
                    else:
                        consolidate_entry(len(per_model), "past",
                                          " Only the latest run of each model is used." if len(per_model) < len(opened) else "")
                        if ss.get("consolidate_where") == "past" and (err := ss.pop("cons_error", None)):
                            st.error(f"Consolidating did not work: {err}")
                        past_box = st.empty()
                        first = opened[-1]
                        meta = {"session_id": first.get("session_id", ""), "artifact_name": first.get("artifact_name", ""),
                                "artifact_type": first.get("artifact_type", "")}
                        cons_target_past = ({mid: past[r["run_id"]] for mid, r in per_model.items()}, past_ids, past_box, meta)
            with st.container(key="models_past"):
                tabs = st.tabs([label(r) for r in opened], default=label(opened[-1]),
                               key=f"past_{'-'.join(r['run_id'] for r in opened)}")
                for r, tab in zip(opened, tabs):
                    with tab:
                        show_opinion(f"past_{r['run_id']}", {"run": past[r["run_id"]], "name": r.get("artifact_name", ""),
                                                             "model": (r.get("models") or {}).get("referee", ""),
                                                             "seconds": r.get("seconds", 0), "run_id": r["run_id"]},
                                     run_model(r))


# --- Run, with live progress (last, so everything above stays on screen meanwhile) ---
where = ss.pop("consolidate_now", None)
target = cons_target if where == "live" else cons_target_past if where == "past" else None
if target and not run_clicked:
    ss["consolidate_where"] = where
    runs_to_join, ids_to_join, cons_box, meta = target
    versions_now = hist.version_numbers(all_runs())
    earlier = cons.earlier_version(meta["session_id"], meta["artifact_name"], meta["artifact_type"])
    if earlier and versions_now.get(earlier.session_id, 0) >= versions_now.get(meta["session_id"], 0):
        earlier = None  # only an older version counts as "earlier"
    cons_box.markdown(progress_html(f"Consolidating {len(runs_to_join)} opinions…",
                                    "The models are hidden as letters, so the judge can't tell which is its own.",
                                    [("referee", f"{JUDGE.name} groups the findings", "busy")]),
                      unsafe_allow_html=True)
    try:
        result = cons.consolidate(client_for(JUDGE), JUDGE.model_id, runs_to_join, ids_to_join, earlier=earlier, **meta)
        cons.save(result)
    except Exception as e:  # shown above the button after the rerun
        ss["cons_error"] = f"{type(e).__name__}: {e}"
    st.rerun()

if run_clicked:
    context = Context(evidence=None if evidence == NOT_SET else evidence, priority_fit=None if fit == NOT_SET else fit)
    name = derive_name(artifact_text, fallback=artifact_type)
    names = {pid: load_persona(pid).name for pid in PANEL} | {"referee": "The Referee"}
    states = {pid: "busy" for pid in PANEL} | {"referee": "wait" if deep else "busy"}
    title = f"Asking {choice.name} to roast “{name}”…"
    subtitle = ("Deep roast · each critic reviews on their own, then The Referee decides." if deep
                else "Quick roast · one pass plays all four critics and The Referee.")

    def draw() -> None:
        progress_box.markdown(progress_html(title, subtitle, [(pid, names[pid], states[pid]) for pid in states]),
                              unsafe_allow_html=True)

    def on_progress(who: str, state: str) -> None:
        states[who] = state
        draw()

    draw()
    started = time.monotonic()
    model = choice.model_id
    run = run_review(client_for(choice), model, artifact_text, artifact_type, context, mode=mode, on_progress=on_progress)
    seconds = time.monotonic() - started
    progress_box.empty()
    record = append_run(run, name, artifact_text, model, seconds=seconds)
    if edited or ss.get("opinion_key") != (artifact_text, artifact_type):
        ss["opinions"] = {}
    ss["opinions"][picked] = {"run": run, "name": name, "model": model, "seconds": seconds, "run_id": record["run_id"]}
    ss["opinion_key"] = (artifact_text, artifact_type)
    ss["active"] = picked
    ss["version"] = ss.get("version", 0) + 1  # reopen the model tabs on the newest opinion
    st.rerun()
