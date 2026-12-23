"""Visual styling for the Streamlit screen, matched to the visual-refresh prototype.

Everything here returns HTML strings. Every piece of model or user text goes
through escape() before it is placed in the markup.
"""

from html import escape

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono&display=swap');

/* Page */
html, body, .stApp, .stMarkdown, button, input, select, label, p, li, [data-testid="stWidgetLabel"] {
  font-family: Inter, sans-serif !important; }
.stApp { background: #f7f7f9; color: #1d2433; }
.block-container { max-width: 1120px; padding-top: 2.2rem; padding-bottom: 4rem; }
header[data-testid="stHeader"] { background: transparent; }
/* Keep the header for its expand-sidebar button; hide the rest of it. */
[data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"], [data-testid="stDecoration"] { display: none; }

/* Header */
.pra-hero { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; margin-bottom: 18px; }
.pra-mark { width: 52px; height: 52px; border-radius: 14px; background: #d92d20; display: flex; align-items: center;
  justify-content: center; box-shadow: 0 6px 16px rgba(217,45,32,.25); flex: 0 0 auto; }
.pra-hero-text { flex: 1 1 300px; }
.pra-title { margin: 0 !important; padding: 0 !important; font-size: 30px !important; font-weight: 800 !important; letter-spacing: -0.02em; line-height: 1.2 !important; color: #1d2433; }
.pra-title [data-testid="stHeaderActionElements"] { display: none; }
.pra-tagline { margin: 2px 0 0; font-size: 15px; color: #5b6475; }
.pra-chip { font-size: 13px; color: #5b6475; background: #fff; border: 1px solid #e4e7ec; border-radius: 999px; padding: 6px 12px; }
.pra-chip b { color: #1d2433; }

/* Input card */
.st-key-input { background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; padding: 20px 22px;
  box-shadow: 0 1px 3px rgba(16,24,40,.06); }
[data-testid="stWidgetLabel"] p { font-size: 13px !important; font-weight: 600 !important; color: #1d2433; }
[data-testid="stSelectbox"] [role="group"], [data-baseweb="input"] {
  background: #fff !important; border: 1px solid #d0d5dd !important; border-radius: 10px !important; }
[data-baseweb="select"] > div * { background-color: transparent !important; }
[data-baseweb="textarea"], [data-baseweb="base-input"] { background: #fff !important; border: none !important; }
[data-testid="stTextArea"] textarea { background: #fff !important; border: 1px solid #d0d5dd !important;
  border-radius: 10px !important; font-family: 'JetBrains Mono', ui-monospace, monospace !important; font-size: 13px; line-height: 1.55; }
.st-key-artifact_type_box { max-width: 320px; }
[data-testid="stExpander"] details { border-radius: 10px; border-color: #e4e7ec; background: #fff; }
.stButton button[kind="primary"] { background: #d92d20; border: 0; border-radius: 10px; font-weight: 700;
  font-size: 15px; min-height: 44px; padding: 0 26px; box-shadow: 0 4px 12px rgba(217,45,32,.22); }
.stButton button[kind="primary"]:hover { background: #b42318; }
.stButton button[kind="primary"], .stButton button[kind="primary"] p { color: #fff; }
/* not ready yet (no text): still red with white text, just paler */
.stButton button[kind="primary"]:disabled { background: #d92d20; color: #fff; opacity: .55; box-shadow: none; }
/* + New Roast: grey with black text */
.st-key-new_roast button { background: #e4e7ec; border: 1px solid rgba(29, 36, 51, .2); border-radius: 8px;
  font-weight: 600; min-height: 44px; }  /* the same border as Load this text */
.st-key-new_roast button, .st-key-new_roast button p { color: #1d2433; font-weight: 700; }
.st-key-new_roast button:hover { background: #d0d5dd; }
/* already on a new roast: clearly fainter */
.st-key-new_roast button:disabled { background: #f2f4f7; border-color: #e4e7ec; }
.st-key-new_roast button:disabled, .st-key-new_roast button:disabled p { color: #98a2b3; }

/* Live progress */
.pra-progress { background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; padding: 18px 22px; margin: 8px 0 4px; }
.pra-progress-title { font-size: 17px; font-weight: 700; }
.pra-progress-sub { font-size: 13px; color: #5b6475; margin-bottom: 10px; }
.pra-bar { height: 8px; background: #eceef2; border-radius: 999px; overflow: hidden; margin-bottom: 6px; }
.pra-bar > div { height: 100%; background: #d92d20; border-radius: 999px; transition: width .4s; }
.pra-row { display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid #f0f1f4; }
.pra-row:last-child { border-bottom: 0; }
.pra-dot { width: 12px; height: 12px; border-radius: 999px; flex: 0 0 auto; }
.pra-row-name { flex: 1; font-size: 15px; font-weight: 600; }
.pra-state { font-size: 14px; font-weight: 600; }
@keyframes pra-pulse { 0%,100% { opacity: .35 } 50% { opacity: 1 } }
.pra-busy { color: #93370d; animation: pra-pulse 1.2s ease-in-out infinite; }

/* Tabs: a segmented pill control */
.stTabs [role="tablist"] { gap: 4px; background: #eceef2; padding: 4px; border-radius: 12px; width: fit-content;
  border: 0 !important; box-shadow: none !important; }
.stTabs [data-testid="stTab"] { height: 40px; padding: 0 18px; border-radius: 9px; font-weight: 600; color: #475467;
  background: transparent; border: 0 !important; box-shadow: none !important; display: flex; align-items: center; }
.stTabs [data-testid="stTab"] p { font-weight: 600 !important; font-size: 14px !important; }
.stTabs [data-testid="stTab"][aria-selected="true"] { background: #fff !important; color: #1d2433 !important;
  box-shadow: 0 1px 3px rgba(16,24,40,.12) !important; }
.stTabs .react-aria-SelectionIndicator { display: none !important; }

/* Verdict banner */
.pra-banner { border-radius: 20px; padding: 26px 28px; display: flex; gap: 28px; flex-wrap: wrap; border: 1px solid; }
.pra-banner-left { flex: 0 0 230px; display: flex; flex-direction: column; gap: 8px; }
.pra-eyebrow { font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; }
.pra-verdict { font-size: 46px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.05; }
.pra-meaning { font-size: 16px; font-weight: 600; line-height: 1.4; }
.pra-banner-note { font-size: 13px; }
.pra-banner-right { flex: 999 1 400px; min-width: 0; display: flex; flex-direction: column; gap: 14px; font-size: 15.5px; line-height: 1.5; }
.pra-fix { display: flex; gap: 10px; align-items: flex-start; margin-top: 6px; }
.pra-num { flex: 0 0 24px; height: 24px; border-radius: 999px; color: #fff; font-size: 13px; font-weight: 700;
  display: flex; align-items: center; justify-content: center; margin-top: 1px; }

/* Scorecard */
.pra-score { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 16px 0; }
.pra-tile { background: #fff; border: 1px solid #e4e7ec; border-top: 4px solid; border-radius: 14px; padding: 14px;
  display: flex; flex-direction: column; gap: 8px; align-items: flex-start; }
.pra-tile-name { font-size: 13px; font-weight: 700; }
.pra-tile-count { font-size: 13px; color: #5b6475; }
@media (max-width: 720px) { .pra-score { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* Next move / must answer */
.pra-boxes { background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; padding: 20px; display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }
.pra-label { font-size: 12px; font-weight: 700; color: #5b6475; letter-spacing: .05em; text-transform: uppercase; }
.pra-boxes p, .pra-boxes li { margin: 6px 0 0; font-size: 15px !important; line-height: 1.5; }
.pra-small { font-size: 13px; color: #5b6475; margin-top: 10px; }

/* Critic cards */
.pra-card { background: #fff; border: 1px solid #e4e7ec; border-top: 4px solid; border-radius: 16px; padding: 20px;
  display: flex; flex-direction: column; gap: 12px; margin-bottom: 16px; }
.pra-card-head { display: flex; align-items: center; gap: 12px; }
.pra-avatar { width: 44px; height: 44px; border-radius: 999px; display: flex; align-items: center; justify-content: center; flex: 0 0 auto; }
.pra-card-name { font-size: 17px; font-weight: 700; }
.pra-role { font-size: 13px; color: #5b6475; }
.pra-roast { margin: 0; font-size: 18px; font-weight: 600; font-style: italic; line-height: 1.35; }
.pra-headline { font-size: 14.5px; line-height: 1.5; color: #344054; }
.pra-finding { border-top: 1px solid #f0f1f4; padding-top: 12px; font-size: 14.5px; line-height: 1.5; }
.pra-meta { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 4px; }
.pra-id { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12px; color: #475467; font-weight: 600; }
.pra-quote { font-size: 13px; color: #5b6475; font-style: italic; margin-top: 4px; }
.pra-must { font-size: 13.5px; background: #f7f7f9; border-radius: 10px; padding: 10px 12px; line-height: 1.45; }
.pra-pill { border-radius: 999px; padding: 3px 10px; font-size: 12px; font-weight: 700; white-space: nowrap; }
.pra-tag { border-radius: 6px; padding: 2px 8px; font-size: 12px; font-weight: 600; background: #f2f4f7; color: #344054; }

/* V1.1: hint, edited note, agreement strip, model tabs */
.pra-hint { display: inline-block; font-size: 14px; color: #344054; background: #eff4ff; border-radius: 10px; padding: 8px 12px; margin-top: 2px; }
.pra-note { font-size: 14px; line-height: 1.5; background: #f2f4f7; border-radius: 10px; padding: 10px 12px; color: #344054; }
.st-key-stale { opacity: .5; }
.pra-strip { background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; padding: 16px 20px; display: flex; flex-direction: column; gap: 12px; margin-bottom: 12px; }
.pra-strip-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; font-size: 15px; }
.pra-ops { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
.pra-op { border: 1px solid #e4e7ec; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 4px; }
.pra-op-running { background: #fffaeb; border-color: #fedf89; }
.pra-op-name { font-size: 13px; font-weight: 700; color: #344054; }
.pra-op-verdict { font-size: 17px; font-weight: 800; }
.pra-op-gist { font-size: 13px; color: #475467; line-height: 1.4; }
.pra-split { font-size: 14px; line-height: 1.5; background: #fffaeb; border-radius: 10px; padding: 10px 12px; color: #7a2e0e; }
/* Model tabs look like pills, unlike the Verdict | Critics | Report tabs inside them */
.st-key-models .stTabs [role="tablist"] { background: transparent !important; padding: 0 !important; gap: 8px !important; }
.st-key-models .stTabs [data-testid="stTab"] { height: 44px; border: 2px solid #d0d5dd !important; border-radius: 999px !important; background: #fff; padding: 0 20px; }
.st-key-models .stTabs [data-testid="stTab"][aria-selected="true"] { background: #1d2433 !important; border-color: #1d2433 !important; color: #fff !important; }
.st-key-models .stTabs [data-testid="stTab"][aria-selected="true"] p { color: #fff !important; }
.st-key-models [class*="st-key-view_"] .stTabs [role="tablist"] { background: #eceef2 !important; padding: 4px !important; gap: 4px !important; }
.st-key-models [class*="st-key-view_"] .stTabs [data-testid="stTab"] { height: 40px; border: 0 !important; border-radius: 9px !important; background: transparent; padding: 0 18px; }
.st-key-models [class*="st-key-view_"] .stTabs [data-testid="stTab"][aria-selected="true"] { background: #fff !important; color: #1d2433 !important; box-shadow: 0 1px 3px rgba(16,24,40,.12) !important; }
.st-key-models [class*="st-key-view_"] .stTabs [data-testid="stTab"][aria-selected="true"] p { color: #1d2433 !important; }

/* Clickable critic tiles (buttons styled as tiles) */
[class*="st-key-tile_"] button { background: #fff !important; border: 1px solid #e4e7ec !important; border-top: 4px solid #98a2b3 !important;
  border-radius: 14px !important; min-height: 112px; padding: 12px 14px !important; justify-content: flex-start !important; text-align: left !important;
  box-shadow: none !important; transition: box-shadow .15s, transform .15s; }
[class*="st-key-tile_"] button:hover { box-shadow: 0 6px 16px rgba(16,24,40,.10) !important; transform: translateY(-1px); }
[class*="st-key-tile_"] button p { font-size: 13px !important; line-height: 1.7 !important; text-align: left; }
[class*="st-key-tile_"][class*="_buyer"] button { border-top-color: #067647 !important; }
[class*="st-key-tile_"][class*="_engineer"] button { border-top-color: #1d4ed8 !important; }
[class*="st-key-tile_"][class*="_user"] button { border-top-color: #6d28d9 !important; }
[class*="st-key-tile_"][class*="_gatekeeper"] button { border-top-color: #b42318 !important; }
.pra-focus { box-shadow: 0 0 0 3px #fde68a, 0 8px 20px rgba(16,24,40,.10); }

/* All Roasts: the side panel */
[data-testid="stSidebar"][data-collapsed="false"] { min-width: 380px; }
.pra-side-sep { border-top: 1px solid #e4e7ec; margin: 2px 0 4px; }
.pra-side-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.pra-side-head b { font-size: 18px; color: #1d2433; }
.pra-side-count { font-size: 12px; color: #5b6475; margin-top: -10px; }
/* All Roasts heading: the title on the left, Expand all and Collapse all on the right */
.st-key-side_head > :first-child { flex: 1 1 auto; }
.st-key-side_head button, [class*="st-key-clear_"] button { padding: 0; min-height: 0; }
.st-key-side_head button p, [class*="st-key-clear_"] button p { font-size: 13px; white-space: nowrap; }
/* a card's heading: a long name wraps and leaves room for Clear */
[class*="st-key-head_fold_"] { flex-wrap: nowrap; }
[class*="st-key-head_fold_"] > [class*="st-key-fold_"] { flex: 1 1 0; min-width: 0; }
[class*="st-key-head_fold_"] > [class*="st-key-clear_"] { flex: 0 0 auto; }
[class*="st-key-fold_"] button > *, [class*="st-key-fold_"] button > * > * { justify-content: flex-start; }
[class*="st-key-fold_"] button, [class*="st-key-fold_"] button * { white-space: normal; text-overflow: clip; }
.pra-side-spec { font-size: 13px; color: #5b6475; }
/* the spec heading in each All Roasts card doubles as its fold button */
[class*="st-key-fold_"] button { padding: 0; min-height: 0; justify-content: flex-start; text-align: left;
  color: #5b6475; gap: 4px; }
[class*="st-key-fold_"] button p { font-size: 13px; }
[class*="st-key-fold_"] button strong { color: #1d2433; }
[class*="st-key-fold_"] button:hover { color: #1d2433; }
.pra-side-spec b { color: #1d2433; }
.pra-side-grey, .pra-side-grey b { color: #98a2b3; }
.pra-side-ver { font-size: 11px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: #5b6475;
  display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.pra-side-ver span { font-weight: 500; text-transform: none; letter-spacing: 0; color: #667085; }
.pra-side-detail { font-size: 12px; color: #667085; margin: -14px 0 0 28px; }
/* Results: what is ticked */
.pra-results-head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.pra-results-head b { font-size: 18px; color: #1d2433; }
.pra-results-head span { font-size: 13px; color: #5b6475; }
.pra-load { font-size: 13px; color: #344054; }
.st-key-load_line { background: #f2f4f7; border-radius: 10px; padding: 8px 12px; }
.pra-empty { font-size: 13px; color: #5b6475; border: 1px dashed #d0d5dd; border-radius: 12px; padding: 14px 16px; }
.pra-versions { display: flex; align-items: stretch; gap: 10px; flex-wrap: wrap; }
.pra-version { flex: 1 1 280px; border: 1px solid #eceef2; border-radius: 14px; padding: 12px; display: flex; flex-direction: column; gap: 8px; }
.pra-version-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; font-size: 13px; }
.pra-version-head span { font-size: 12px; font-weight: 600; color: #5b6475; }
.pra-arrow { display: flex; align-items: center; color: #98a2b3; font-size: 22px; font-weight: 700; }
.pra-split-plain { background: #f2f4f7; color: #344054; }
/* Empty slots take no space. */
.st-key-slot_loaded:not(:has(.stElementContainer)), .st-key-slot_own_type:not(:has(.stElementContainer)) { display: none; }
/* Consolidated findings */
.pra-cons { background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; padding: 20px 22px; display: flex; flex-direction: column; gap: 18px; margin-top: 4px; }
.pra-chead { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; align-items: flex-start; }
.pra-cbig { font-size: 21px; font-weight: 800; margin: 4px 0; color: #1d2433; }
.pra-cnote { font-size: 13px; color: #667085; }
.pra-cchips { display: flex; gap: 8px; flex-wrap: wrap; }
.pra-cchip { border-radius: 999px; padding: 5px 11px; font-size: 13px; font-weight: 700; }
.pra-cwarn { background: #fffaeb; color: #7a2e0e; border-radius: 8px; padding: 8px 12px; font-size: 13px; }
.pra-ctitle { font-size: 14px; font-weight: 700; color: #1d2433; margin-bottom: -10px; }
.pra-grid { border: 1px solid #e4e7ec; border-radius: 10px; overflow: hidden; font-size: 13px; }
.pra-grow { display: grid; border-bottom: 1px solid #f0f1f4; align-items: center; }
.pra-grow > span { padding: 7px 12px; display: flex; align-items: center; gap: 6px; color: #344054; }
.pra-grow > span em { color: #98a2b3; font-style: normal; }
.pra-grow i { width: 10px; height: 10px; border-radius: 999px; display: inline-block; }
.pra-grow .pra-gap { color: #98a2b3; }
.pra-ghead { background: #f9fafb; font-weight: 600; }
.pra-ghead > span { color: #475467; }
.pra-csec { display: flex; flex-direction: column; gap: 8px; }
.pra-csec-head { display: flex; align-items: center; gap: 10px; }
.pra-csec-head i { width: 10px; height: 10px; border-radius: 999px; display: inline-block; }
.pra-csec-head b { font-size: 16px; color: #1d2433; }
.pra-csec-head span { font-size: 13px; color: #667085; }
.pra-citem { border: 1px solid #e4e7ec; border-left: 4px solid; border-radius: 10px; padding: 11px 14px; display: flex; flex-direction: column; gap: 7px; }
.pra-ctext { font-size: 15px; font-weight: 600; line-height: 1.45; color: #1d2433; }
.pra-cquote { font-size: 13px; color: #475467; font-style: italic; border-left: 2px solid #d0d5dd; padding-left: 10px; }
.pra-cites { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
.pra-cites code { font-size: 12px; font-weight: 600; border-radius: 6px; padding: 2px 7px; background: #f2f4f7; color: #344054; }
.pra-missed { font-size: 12px; color: #b54708; font-weight: 600; margin-left: 4px; }
.pra-csides { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.pra-cside { background: #f9fafb; border-radius: 8px; padding: 8px 10px; font-size: 13px; line-height: 1.45; color: #344054; }
.pra-csettle { font-size: 13px; color: #344054; }
.pra-cnext { background: #1d2433; color: #fff; border-radius: 14px; padding: 15px 18px; }
.pra-cnext div { font-size: 12px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #fda29b; }
.pra-cnext p { margin: 6px 0 0; font-size: 16px; line-height: 1.5; color: #fff; }
/* Consolidated findings, crisp */
.st-key-crisp_results { background: #fff; border: 1px solid #e4e7ec; border-radius: 16px;
  box-shadow: 0 1px 3px rgba(16,24,40,.06); padding: 22px 26px; gap: 10px; }
.pra-roast { font-size: 15px; font-style: italic; color: #b42318; margin-top: 6px; }
.pra-bottom { font-size: 22px; font-weight: 800; color: #1d2433; line-height: 1.3; margin-top: 2px; }
.pra-landed { margin-top: 8px; font-size: 14px; color: #05603a; background: #ecfdf3; border-radius: 8px; padding: 8px 12px; }
.pra-sec { display: flex; align-items: center; gap: 8px; margin: 14px 0 2px; }
.pra-sec i { width: 22px; height: 22px; border-radius: 999px; display: inline-flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 800; font-style: normal; }
.pra-sec b { font-size: 16px; color: #1d2433; }
.pra-sec span { font-size: 13px; color: #98a2b3; }
details.pra-row { border-bottom: 1px solid #f2f4f7; padding: 7px 0; }
details.pra-row summary { list-style: none !important; display: flex !important; align-items: baseline; gap: 12px; cursor: pointer; width: 100%; }
details.pra-row summary::-webkit-details-marker { display: none; }
details.pra-row summary::before { content: "▸"; color: #98a2b3; font-size: 12px; width: 12px; flex: none; }
details.pra-row[open] summary::before { content: "▾"; }
.pra-rtext { flex: 1 1 auto; min-width: 0; font-size: 15px; line-height: 1.45; color: #1d2433; }
.pra-ask { margin-left: auto; flex: none; font-size: 13px; color: #475467; white-space: nowrap; }
.pra-tag { margin-left: auto; flex: none; font-size: 12px; font-weight: 700; border-radius: 999px; padding: 2px 9px; white-space: nowrap; }
.pra-rmore { margin: 6px 0 2px 22px; display: flex; flex-direction: column; gap: 6px; font-size: 13px; color: #475467; }
.pra-rmore code { font-size: 12px; background: #f2f4f7; color: #344054; border-radius: 6px; padding: 2px 7px; align-self: flex-start; }
.pra-ask + .pra-tag { margin-left: 0; }
.pra-cfoot { font-size: 12px; color: #98a2b3; }
[class*="st-key-crisp_"] [data-testid="stCheckbox"] { border-bottom: 1px solid #f2f4f7; padding: 4px 0; }
[class*="st-key-crisp_"] [data-testid="stCheckbox"] p { font-size: 15px; }
/* Combined report: its buttons and the file preview */
[class*="st-key-cr_actions_"] { margin-top: 10px; }
[class*="st-key-cr_actions_"] [data-testid="stCheckbox"] { border-bottom: 0; }
[class*="st-key-cr_file_"] h1 { font-size: 24px !important; padding: 4px 0 8px !important; }
[class*="st-key-cr_file_"] h2 { font-size: 19px !important; padding: 14px 0 6px !important; }
[class*="st-key-cr_file_"] h3 { font-size: 16px !important; padding: 10px 0 4px !important; }
[class*="st-key-cr_file_"] h4 { font-size: 15px !important; padding: 8px 0 2px !important; }
[class*="st-key-cr_file_"] .stMarkdown :is(p, li) { font-size: 15px; }
[class*="st-key-cons_entry_"] { background: #f9fafb; border: 1px solid #eceef2; border-radius: 12px; padding: 14px 16px; }
.pra-entry { display: flex; flex-direction: column; gap: 3px; }
[class*="st-key-cons_entry_"] [data-testid="stCaptionContainer"] { text-align: right; }
.pra-entry b { font-size: 15px; color: #1d2433; }
.pra-entry span { font-size: 13px; color: #475467; }
</style>
"""

FLAME = (
    '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true"><path d="M12 2c1 3 4 5 4 9a4 4 0 0 1-8 0c0-2 1-3 1-3s-3 1-3 6a6 6 0 0 0 '
    '12 0c0-6-6-8-6-12z"></path></svg>'
)

_ICON_PATHS = {
    "buyer": '<rect x="3" y="7" width="18" height="13" rx="2"></rect><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>',
    "engineer": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"></path>',
    "user": '<circle cx="12" cy="8" r="4"></circle><path d="M4 21a8 8 0 0 1 16 0"></path>',
    "gatekeeper": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"></path>',
    "referee": '<path d="M12 3v18M5 7h14M5 7l-3 6a3 3 0 0 0 6 0zM19 7l-3 6a3 3 0 0 0 6 0z"></path>',
}

# Accent colour and soft tint per critic. Unknown personas get neutral grey.
PERSONA_STYLE = {
    "buyer": ("#067647", "#ecfdf3"),
    "engineer": ("#1d4ed8", "#eff4ff"),
    "user": ("#6d28d9", "#f4f0ff"),
    "gatekeeper": ("#b42318", "#fef3f2"),
    "referee": ("#1d2433", "#f2f4f7"),
}
DEFAULT_STYLE = ("#475467", "#f2f4f7")

SEVERITY = {
    "Critical": ("#fee4e2", "#912018"),
    "Major": ("#fef0c7", "#93370d"),
    "Minor": ("#d1e9ff", "#194185"),
    "No material concern": ("#dcfae6", "#085d3a"),
}
# Verdict banner: (background, border, text)
VERDICT_STYLE = {
    "Proceed": ("#ecfdf3", "#abefc6", "#067647"),
    "Proceed with conditions": ("#fffaeb", "#fedf89", "#b54708"),
    "Rework": ("#fef3f2", "#fecdca", "#b42318"),
}
NO_VERDICT_STYLE = ("#f2f4f7", "#e4e7ec", "#475467")


def persona_style(persona_id: str) -> tuple[str, str]:
    return PERSONA_STYLE.get(persona_id, DEFAULT_STYLE)


def icon(persona_id: str, size: int = 22) -> str:
    color, _ = persona_style(persona_id)
    paths = _ICON_PATHS.get(persona_id, '<circle cx="12" cy="12" r="8"></circle>')
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


def pill(text: str, colors: tuple[str, str]) -> str:
    bg, fg = colors
    return f'<span class="pra-pill" style="background:{bg};color:{fg}">{escape(text)}</span>'


def severity_pill(severity: str) -> str:
    return pill(severity, SEVERITY.get(severity, ("#f2f4f7", "#344054")))


def tag(text: str) -> str:
    return f'<span class="pra-tag">{escape(text)}</span>'


def progress_html(title: str, subtitle: str, rows: list[tuple[str, str, str]]) -> str:
    """rows: (persona_id, display name, state) where state is busy, done, error or wait."""
    states = {
        "busy": '<span class="pra-state pra-busy">Thinking…</span>',
        "done": '<span class="pra-state" style="color:#067647">✓ Done</span>',
        "error": '<span class="pra-state" style="color:#b42318">Did not answer</span>',
        "wait": '<span class="pra-state" style="color:#667085">Waiting for critics</span>',
    }
    finished = sum(s in ("done", "error") for _, _, s in rows)
    pct = max(6, round(100 * finished / len(rows)))
    body = "".join(
        f'<div class="pra-row"><span class="pra-dot" style="background:{persona_style(pid)[0]}"></span>'
        f'<span class="pra-row-name">{escape(name)}</span>{states[state]}</div>'
        for pid, name, state in rows
    )
    return (f'<div class="pra-progress"><div class="pra-progress-title">{escape(title)}</div>'
            f'<div class="pra-progress-sub">{escape(subtitle)}</div>'
            f'<div class="pra-bar"><div style="width:{pct}%"></div></div>{body}</div>')
