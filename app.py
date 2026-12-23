"""Product Roast Arena: the Streamlit screen.

    python -m streamlit run app.py
"""

import hashlib
import re
import time
import typing
from pathlib import Path
from html import escape

import streamlit as st
from dotenv import load_dotenv

from arena.artifacts import derive_name, load_custom_types, save_custom_type
from arena import consolidate as cons
from arena import history as hist
from arena import opinions as op
from arena.llm import model_label
from arena.models import client_for, display_name, id_for, load_judge, load_models
from arena.report import combined_filename, combined_markdown, to_markdown
from arena.review import run_review
from arena.runlog import all_runs, append_run, local_time, session_id
from arena.schemas import MAX_BACKGROUND, QUOTE_NOT_FOUND, VERDICT_MEANING, Context, Evidence, PriorityFit, ReviewRun
from arena.stages import ARTIFACT_TYPES, TYPE_HELP, stage_question
from arena.panel import PANEL
from arena.personas import load_persona, persona_title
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
st.set_page_config(page_title="Product Roast Arena", page_icon="🔥", layout="wide", initial_sidebar_state="expanded")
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
    st.session_state["consolidate_now"] = where  # "results", the only place it is offered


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

# Two views: "new" shows the input to roast something; "review" shows only the results of the runs ticked in
# All Roasts. Ticking a run opens the review view; + New Roast or Load this text opens the new one.
SAMPLE = Path(__file__).resolve().parent / "examples" / "audit_log_export.md"
DRAFT_KEYS = ("artifact_text", "artifact_type", "new_type", "evidence", "fit", "background", "deep")
for k in DRAFT_KEYS:  # a widget's value is dropped when it isn't drawn; keep the draft while reviewing
    if k in st.session_state:
        st.session_state[k] = st.session_state[k]
st.session_state.setdefault("view", "new")
VIEW = st.session_state["view"]


def start_fresh() -> None:
    """Empty the box and forget its opinions, for a roast of something new."""
    for k in ("artifact_text", "new_type", "background"):
        st.session_state[k] = ""
    st.session_state["evidence"] = st.session_state["fit"] = NOT_SET
    st.session_state["opinions"], st.session_state["opinion_key"] = {}, None
    st.session_state["pending_ticks"] = []


def try_sample() -> None:
    """Fill the empty box with the sample spec, so a first visit has something to roast."""
    st.session_state["artifact_text"] = SAMPLE.read_text(encoding="utf-8")
    st.session_state["artifact_type"] = "Specification"


def model_id_of(value) -> str:
    """The model id for a pick. The dropdown can hand back its label ("✓ Claude", "GPT (needs …)") instead of
    the id, for example after the view changed and the dropdown was drawn again; map that back to the model."""
    if value in BY_ID:
        return value
    name = str(value or "").removeprefix("✓ ").split(" (needs ")[0].strip()
    return next((m.id for m in MODELS if m.name == name), MODELS[0].id)


ss = st.session_state
ss["picked"] = model_id_of(ss.get("picked"))
if VIEW == "review":  # the input is hidden: read the draft from where the widgets keep it
    artifact_type = ss.get("new_type", "").strip() if ss.get("artifact_type") == OTHER else ss.get("artifact_type", "")
    artifact_text = ss.get("artifact_text", "")
    evidence, fit = ss.get("evidence", NOT_SET), ss.get("fit", NOT_SET)
    background = ss.get("background", "")
    ss.setdefault("opinions", {})
    ss.setdefault("picked", MODELS[0].id)
    opinions = ss["opinions"]
    edited = bool(opinions) and ss.get("opinion_key") != (artifact_text, artifact_type)
    picked, choice, run_clicked, deep, mode = ss["picked"], BY_ID[ss["picked"]], False, False, "single"

if VIEW == "new":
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
            background = st.text_area(
                "Anything the critics should know?", height=110, key="background", max_chars=MAX_BACKGROUND,
                placeholder="Who it's for, what you've already tried, constraints, decisions already made.",
                help="Helps the critics understand the situation. They still review only the text above, so anything "
                     "its readers need should be in the text too.")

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
            # Each control takes the width it needs, and the row wraps when it runs out, so no label is squeezed.
            with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
                c_run, c_deep = st.container(width="content"), st.container(width="content")
                c_pick = st.container(horizontal=True, vertical_alignment="center", gap="small", width="content")
            pick_key = "model_pick_" + "-".join(order)  # a new list order is a new widget; keep the last pick

            def keep_pick() -> None:
                ss["picked"] = model_id_of(ss[pick_key])

            c_pick.markdown("**Model**", width="content")
            picked = c_pick.selectbox(
                "Model", order, index=order.index(ss["picked"]) if ss["picked"] in order else 0, key=pick_key,
                format_func=lambda i: op.option_label(BY_ID[i].name, i in answered, edited, BY_ID[i].available(), BY_ID[i].needs),
                on_change=keep_pick, label_visibility="collapsed", width=245,
            )
            picked = ss["picked"] = model_id_of(picked)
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
                     "They're still in All Roasts, on the left.</div>")
        if artifact_text or opinions:
            st.button("Start fresh", key="start_fresh", on_click=start_fresh, type="tertiary", icon=":material/restart_alt:",
                      help="Empty the box to roast something new. Your earlier runs stay in All Roasts.")
        else:  # the same spot as Start fresh, so nothing moves when one replaces the other
            st.button("Try a sample", key="try_sample", on_click=try_sample, type="tertiary", icon=":material/description:",
                      help="Fill the box with a sample spec, a scheduled audit-log export. Nothing runs until you click Roast it.")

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
        f'<span class="pra-meaning" style="color:{fg}">{escape(VERDICT_MEANING[run.verdict_shown])}</span>'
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
            inner = (f'<span class="pra-tile-name" style="color:{color}">{escape(persona_title(c.persona_id))}</span>'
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
        return (f'<div class="pra-card" style="border-top-color:{color}"><div class="pra-card-name">{escape(persona_title(c.persona_id))}</div>'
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
        if f.quote_not_found:
            quote = f'<div class="pra-small">⚠ {escape(QUOTE_NOT_FOUND)}</div>'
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
                               file_name=f"roast-report-{run_id}-{run.mode}.md", mime="text/markdown")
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


def preview_safe(report: str) -> str:
    """The report for st.markdown: no maths, colour or icon codes, HTML, links or images from model text."""
    return re.sub(r":(?=[a-z])", r"\\:", report.replace("$", r"\$").replace("<", "&lt;").replace("](", r"]\("))


def combined_download(c: cons.Consolidation, where: str, versions: dict[str, int], runs: dict[str, ReviewRun]) -> None:
    """The combined report's buttons. The preview opens under them."""
    report = combined_markdown(c, runs, {m: model_name(m) for m in c.run_ids}, cons.ticked(c.key),
                               version=versions.get(c.session_id),
                               earlier_version=versions.get(c.progress.session_id) if c.progress else None,
                               judge=model_label(c.judge_model))
    preview = f"preview_{where}_{c.key}"
    with st.container(key=f"cr_actions_{where}", horizontal=True, vertical_alignment="center"):
        st.download_button("Download combined report", report, key=f"dl_combined_{where}", type="primary",
                           icon=":material/download:", file_name=combined_filename(c.artifact_name, versions.get(c.session_id)),
                           mime="text/markdown", help="One file: this view with your ticks, then every model's full review")
        is_open = st.toggle("Preview the file", key=preview)
    if is_open:
        with st.container(key=f"cr_file_{where}", border=True, height=520):
            formatted, raw = st.tabs(["Formatted", "Markdown text"])
            formatted.markdown(preview_safe(report))
            raw.code(report, language="markdown", wrap_lines=True)


def show_consolidation(c: cons.Consolidation, where: str, versions: dict[str, int], runs: dict[str, ReviewRun]) -> None:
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
            progress = (f'<div class="pra-landed"><b>Since {label}:</b> ✓ {landed} of {landed + still} fixes landed'
                        f' · {still} still open · {new} new</div>')
        warnings = "".join(f'<div class="pra-cwarn">⚠ {escape(w)}</div>' for w in c.warnings)
        html(f'<div class="pra-label">Consolidated · {escape(names)}</div>{roast}'
             f'<div class="pra-bottom">{escape(c.bottom_line())}</div><div class="pra-cnote">{escape(sub)}</div>'
             f'{progress}{warnings}')
        combined_download(c, where, versions, runs)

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


cons_target = None  # (runs, run_ids, box, meta) to consolidate at the end of the script, when asked


# --- Runs: helpers ---------------------------------------------------------------------
def run_model(r: dict) -> str:
    models = r.get("models") or {}
    return display_name(models.get("referee") or next(iter(models.values()), ""), MODELS)


def run_model_id(r: dict) -> str | None:
    models = r.get("models") or {}
    return id_for(models.get("referee") or next(iter(models.values()), ""), MODELS)


def run_mode(r: dict) -> str:
    return "Deep" if r.get("mode") == "panel" else "Quick"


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
    """The panel above runs that are not one opinion per model on one text: one group per version
    (or one plain row for the same text)."""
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


TICK = "pick_"  # the side panel's checkbox keys: pick_<run id>


def reload_text(r: dict) -> None:
    """'Load this text': put a past text back in the arena with its type, context and earlier opinions."""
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
    ss["background"] = context.get("background") or ""
    latest = hist.latest_per_model(history_now, session, kind, run_model_id)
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
    ss["pending_ticks"] = [x["run_id"] for x in restored.values()]  # the results show this text's opinions
    ss["view"] = "new"
    version = hist.version_numbers(history_now).get(session)
    n = len(restored)
    ss["loaded_note"] = (f"Loaded V{version} of {r.get('artifact_name', 'your text')} ({kind}), with {n} earlier "
                         f"{'opinion' if n == 1 else 'opinions'}. Pick a model to add another.")


def clear_ticks() -> None:
    for k in [k for k in ss if str(k).startswith(TICK)]:
        ss[k] = False
    ss["hist_lock"] = None


VERDICT_COLOR = {"Proceed": "green", "Proceed with conditions": "orange", "Rework": "red"}


def tick_label(r: dict) -> str:
    verdict = r.get("verdict_shown")
    short = "Proceed w/ conditions" if verdict == "Proceed with conditions" else verdict
    badge = f":{VERDICT_COLOR[verdict]}-background[{short}]" if verdict in VERDICT_COLOR else ":gray-background[No verdict]"
    return f"**{md_safe(run_model(r))}** · {run_mode(r)} · {badge}"


def tick_detail(r: dict) -> str:
    n = r.get("finding_count", 0)
    when = local_time(r.get("timestamp", ""))[-5:]  # the time; the version line above has the day
    return (f"{n} finding{'' if n == 1 else 's'} · {r.get('seconds', 0):.0f}s · {r.get('run_id', '')}"
            + (f" · {when}" if when else ""))


# --- Runs: the side panel ---------------------------------------------------------------
# Every run is a checkbox, grouped by spec and then by version. The results area at the top shows
# whatever is ticked. Only runs of one spec and type can be ticked together, because a different
# type is judged against a different bar.
history = all_runs()
newest_first = list(reversed(history))
versions = hist.version_numbers(history)

for k in [k for k in ss if str(k).startswith(TICK)]:  # a folded card draws no checkboxes; keep its ticks
    ss[k] = ss[k]
if (pending := ss.pop("pending_ticks", None)) is not None:  # after a roast or a load: tick that text's opinions
    for k in [k for k in ss if str(k).startswith(TICK)]:
        ss[k] = False
    for rid in pending:
        ss[TICK + rid] = True
    ss["hist_lock"] = None

ticked = [r for r in newest_first if ss.get(TICK + r.get("run_id", ""))]
lock = hist.choose_lock(ticked, ss.get("hist_lock"))
ss["hist_lock"] = lock
for r in ticked:
    if hist.spec_of(r) != lock:  # a run of another spec can't stay ticked
        ss[TICK + r["run_id"]] = False
ticked = [r for r in ticked if hist.spec_of(r) == lock]

box_sid = session_id(artifact_text) if artifact_text.strip() else None
specs = list(dict.fromkeys(hist.spec_of(r) for r in newest_first))  # the newest roasted spec first

def new_roast() -> None:
    """+ New Roast: an empty box for something new. A roasted text goes (it stays in All Roasts); a draft
    that was never roasted stays in the box, so nothing typed is lost."""
    ss["view"] = "new"
    if ss.get("opinions") and not edited:
        start_fresh()
    else:
        ss["pending_ticks"] = []


def toggle_fold(fold: str) -> None:
    """Fold a spec's card in All Roasts, or open it again."""
    ss.setdefault("folded", set()).symmetric_difference_update({fold})


def fold_key(spec: tuple[str, str]) -> str:
    return "fold_" + hashlib.sha1("\x1f".join(spec).encode()).hexdigest()[:10]


def fold_all(fold: bool) -> None:
    """Collapse all or Expand all: every card in All Roasts at once. Ticks stay."""
    ss["folded"] = {fold_key(s) for s in specs} if fold else set()


def back_to_roast() -> None:
    """Back to this roast: the input again, with the text and its own opinions as they were."""
    ss["view"] = "new"
    ss["pending_ticks"] = [o["run_id"] for o in ss.get("opinions", {}).values()] if not edited else []


def to_review() -> None:
    ss["view"] = "review"


with st.sidebar:
    # Greyed out, not hidden, until there is a roast to move on from: hiding it would make the list below jump
    # when a tick opens the review view.
    already_new = VIEW == "new" and not ss.get("opinions")
    st.button("New Roast", key="new_roast", icon=":material/add:", on_click=new_roast, width="stretch",
              disabled=already_new, help="You're already on a new roast." if already_new else None)
    html('<div class="pra-side-sep"></div>')
    texts = len({r.get("session_id") for r in history})
    count = f"{len(history)} {'run' if len(history) == 1 else 'runs'} · {texts} {'text' if texts == 1 else 'texts'}"
    if not history:
        html('<div class="pra-side-head"><b>All Roasts</b></div>')
        st.caption("Every roast you do is listed here. Tick runs to see them at the top.")
    else:
        n_folded = len({fold_key(s) for s in specs} & ss.setdefault("folded", set()))
        with st.container(horizontal=True, vertical_alignment="center", gap="small", key="side_head"):
            html('<div class="pra-side-head"><b>All Roasts</b></div>')
            st.button("Expand all", key="expand_all", on_click=fold_all, args=(False,), type="tertiary",
                      disabled=not n_folded, width="content")
            st.button("Collapse all", key="collapse_all", on_click=fold_all, args=(True,), type="tertiary",
                      disabled=n_folded == len(specs), width="content")
        html(f'<div class="pra-side-count">{count}</div>')
        for spec in specs:
            spec_runs = [r for r in newest_first if hist.spec_of(r) == spec]
            other = lock is not None and spec != lock
            # Each spec's card folds away with the arrow in its heading; cards start open.
            fold = fold_key(spec)
            folded = fold in ss["folded"]
            n_ticked = sum(1 for r in ticked if hist.spec_of(r) == spec)
            name, kind = md_safe(spec[0] or "Untitled"), md_safe(spec[1])
            label = (f":gray[{name} · {kind}]" if other else f"**{name}** · {kind}") + (f" · :red[{n_ticked} ticked]" if folded and n_ticked else "")
            with st.container(border=True):
                with st.container(horizontal=True, vertical_alignment="top", gap="small", key=f"head_{fold}"):
                    st.button(label, key=fold, on_click=toggle_fold, args=(fold,), type="tertiary",
                              icon=":material/chevron_right:" if folded else ":material/expand_more:",
                              help="Show this spec's runs" if folded else "Fold this spec's runs away")
                    if n_ticked:  # only one spec can be ticked at a time, so this clears every tick
                        st.button("Clear", key=fold.replace("fold_", "clear_"), on_click=clear_ticks, type="tertiary",
                                  help="Untick this spec's runs, across all versions and models", width="content")
                if folded:
                    continue
                for sid in dict.fromkeys(r.get("session_id") for r in spec_runs):
                    runs_of_text = [r for r in spec_runs if r.get("session_id") == sid]
                    where_text = "the text in the box" if sid == box_sid else hist.day(runs_of_text[0].get("timestamp", ""))
                    html(f'<div class="pra-side-ver">V{versions.get(sid, "?")} · {escape(where_text)}'
                         f'<span>Text ID {escape(sid or "")}</span></div>')
                    for r in runs_of_text:
                        st.checkbox(tick_label(r), key=TICK + r["run_id"], disabled=other, on_change=to_review)
                        html(f'<div class="pra-side-detail">{escape(tick_detail(r))}</div>')
        if lock and len(specs) > 1:
            st.caption("Others are greyed out while you compare this one, because they can't be compared fairly.")
        st.caption(f"{len(ticked)} ticked · showing at the top" if ticked else "Tick runs to see them at the top.")


# --- Results: whatever is ticked in the side panel ---------------------------------------
running = picked if run_clicked else None
opened = []  # ticked runs, oldest first
past = {}  # run id -> ReviewRun
broken = []
for r in reversed(ticked):
    try:
        past[r["run_id"]] = ReviewRun.model_validate(r["run"])
        opened.append(r)
    except Exception:
        broken.append(r.get("run_id", "?"))

sids = list(dict.fromkeys(r.get("session_id") for r in opened))
many_texts = len(sids) > 1
on_box_text = bool(opened) and sids == [box_sid]
old_sid = session_id(ss["opinion_key"][0]) if ss.get("opinion_key") else None
stale = edited and not run_clicked and bool(opened) and sids == [old_sid]
if running and (edited or not on_box_text):
    opened = []  # a fresh start hides the runs on another text

model_ids = [run_model_id(r) for r in opened]
one_per_model = not many_texts and None not in model_ids and len(set(model_ids)) == len(model_ids)
if one_per_model:  # one opinion per model on one text: show them in the usual model order
    order_of = {m.id: i for i, m in enumerate(MODELS)}
    opened.sort(key=lambda r: order_of[run_model_id(r)])


def result_label(r: dict) -> str:
    prefix = f"V{versions.get(r.get('session_id'), '?')} · " if many_texts else ""
    return f"{prefix}{run_model(r)} · {run_mode(r)}"


base_labels = [result_label(r) for r in opened]
labels = {r["run_id"]: base + (f" · {r['run_id']}" if base_labels.count(base) > 1 else "")
          for r, base in zip(opened, base_labels)}

if opened or running or broken:
    st.write("")
    with st.container(key="stale" if stale else "fresh"):
        for rid in broken:
            st.warning(f"Run {rid} could not be opened. Its saved data is incomplete.")
        if opened:
            first = opened[0]
            newest = max(opened, key=lambda r: (versions.get(r.get("session_id"), 0), r.get("timestamp", "")))
            name = first.get("artifact_name", "") or "your text"
            if many_texts:
                which = ", ".join(f"V{versions.get(s, '?')}" for s in sorted(sids, key=lambda s: versions.get(s, 0)))
                what = f"{len(opened)} runs · {which} of {name}"
            else:
                what = (f"{len(opened)} {'run' if len(opened) == 1 else 'runs'} · V{versions.get(sids[0], '?')} of {name}"
                        + (" · the text in the box" if on_box_text else ""))
            html(f'<div class="pra-results-head"><b>Results</b><span>{escape(what)}</span></div>')
            newest_sid = newest.get("session_id")
            if VIEW == "review" and newest_sid == box_sid:  # the text in the box: just go back to it
                with st.container(horizontal=True, vertical_alignment="center", key="load_line"):
                    html(f'<div class="pra-load">These runs are on the text you were working on.</div>')
                    st.button("Back to this roast", key="back_to_roast", on_click=back_to_roast, width="content")
            elif newest_sid != box_sid and not stale and not running:  # runs on a past text: offer to load it
                can_reload = bool(hist.saved_text(newest_sid, history))
                with st.container(horizontal=True, vertical_alignment="center", key="load_line"):
                    html(f'<div class="pra-load">{"The newest version you ticked is" if many_texts else "These runs are on"} '
                         f'V{versions.get(newest_sid, "?")} of {escape(name)}, which is not the text in the box.</div>')
                    st.button("Load this text", key="load_text", on_click=reload_text, args=(newest,),
                              disabled=not can_reload, width="content")
                if not can_reload:
                    st.caption("This run was saved before texts were kept. Roast the same text once, and it can be reloaded.")

        if one_per_model or running:
            cards = [(run_model(r), past[r["run_id"]]) for r in opened if run_model_id(r) != running]
            if running:
                cards.append((BY_ID[running].name, None))
            html(strip_html(cards))
        else:
            def tension(r: dict) -> str:
                run = past[r["run_id"]]
                return run.referee.verdict.biggest_tension if run.referee and run.referee.status == "ok" else ""

            html(comparison_html(hist.compare(opened, versions, lambda r: labels[r["run_id"]], tension), past))

        if len({past[r["run_id"]].context.for_prompt() for r in opened}) > 1:
            st.caption("These runs were given different optional context, so some differences may come from that.")

        per_model = {}
        for r in sorted(opened, key=lambda r: r.get("timestamp", "")):  # oldest first, so the latest run per model wins
            if mid := run_model_id(r):
                per_model[mid] = r
        with st.container(key="slot_consolidate"):
            if running or stale or len(opened) < 2:
                pass
            elif many_texts:  # merging findings about different versions would mix fixed and unfixed issues
                st.caption("Consolidate findings works on runs of exactly the same text. These runs are on different "
                           "versions, so tick runs that share one Text ID.")
            elif len(per_model) < 2:
                st.caption("To consolidate findings, tick runs from at least two different models on this text.")
            else:
                run_ids = {m.id: per_model[m.id]["run_id"] for m in MODELS if m.id in per_model}
                saved = cons.find(run_ids)
                if saved:
                    show_consolidation(saved, "results", versions, {m: past[r] for m, r in run_ids.items()})
                else:
                    consolidate_entry(len(per_model), "results",
                                      " Only the latest run of each model is used." if len(per_model) < len(opened) else "")
                    if err := ss.pop("cons_error", None):
                        st.error(f"Consolidating did not work: {err}")
                    cons_box = st.empty()
                    meta = {"session_id": first.get("session_id", ""), "artifact_name": first.get("artifact_name", ""),
                            "artifact_type": first.get("artifact_type", "")}
                    cons_target = ({mid: past[per_model[mid]["run_id"]] for mid in run_ids}, run_ids, cons_box, meta)

        if opened:
            active = [r for r in opened if run_model_id(r) == ss.get("active")]
            default = (active or opened)[-1]
            with st.container(key="models"):
                tabs = st.tabs([labels[r["run_id"]] for r in opened], default=labels[default["run_id"]],
                               key=f"results_{'-'.join(r['run_id'] for r in opened)}_{ss.get('version', 0)}")
                for r, tab in zip(opened, tabs):
                    with tab:
                        show_opinion(f"run_{r['run_id']}", {"run": past[r["run_id"]], "name": r.get("artifact_name", ""),
                                                            "model": (r.get("models") or {}).get("referee", ""),
                                                            "seconds": r.get("seconds", 0), "run_id": r["run_id"]},
                                     run_model(r))
elif history and VIEW == "review":
    st.write("")
    html('<div class="pra-empty">Tick runs in <b>All Roasts</b> on the left to see their results here, '
         'or click <b>New Roast</b> to roast something new.</div>')


# --- Run, with live progress (last, so everything above stays on screen meanwhile) ---
where = ss.pop("consolidate_now", None)
if where and cons_target and not run_clicked:
    runs_to_join, ids_to_join, cons_box, meta = cons_target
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
    context = Context(evidence=None if evidence == NOT_SET else evidence, priority_fit=None if fit == NOT_SET else fit,
                      background=background)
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
    ss["pending_ticks"] = [o["run_id"] for o in ss["opinions"].values()]  # the results show this text's opinions
    ss["version"] = ss.get("version", 0) + 1  # reopen the model tabs on the newest opinion
    st.rerun()
