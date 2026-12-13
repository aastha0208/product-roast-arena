"""Visual styling for the Streamlit screen, matched to the design prototype."""

from html import escape

CSS = """
<style>
.block-container { max-width: 980px; padding-top: 2.5rem; }
h1 { font-weight: 700; letter-spacing: -0.01em; }

/* Verdict card */
.st-key-verdict { background: #fff7e8; border: 1px solid #f3d6a4; border-radius: 12px; padding: 22px 24px; }
.pra-eyebrow { font-size: 13px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #9a4a00; }
.pra-verdict { font-size: 28px; font-weight: 700; margin: 2px 0 6px; }
.pra-small { font-size: 12px; color: #7a5a2a; }

/* Critic cards */
[class*="st-key-critic-"] { border: 1px solid #e3e5ea; border-radius: 12px; padding: 16px 18px; background: #fff; }
.pra-critic-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.pra-critic-name { font-size: 15px; font-weight: 700; }
.pra-role { font-size: 13px; color: #5c5f6a; }
.pra-headline { font-size: 14px; font-weight: 600; line-height: 1.45; margin: 6px 0 4px; }
.pra-finding { font-size: 14px; line-height: 1.45; margin-top: 10px; }
.pra-meta { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 3px; }
.pra-id { font-family: 'Source Code Pro', ui-monospace, monospace; font-size: 12px; color: #454852; }
.pra-quote { font-size: 13px; color: #5c5f6a; font-style: italic; margin-top: 3px; }
.pra-must { font-size: 13px; background: #f6f7f9; border-radius: 8px; padding: 8px 10px; margin-top: 12px; line-height: 1.4; }
.pra-pill { border-radius: 999px; padding: 2px 9px; font-size: 12px; font-weight: 600; white-space: nowrap; }

/* Runs on this text */
.st-key-runs { background: #f6f7f9; border: 1px solid #e3e5ea; border-radius: 12px; padding: 18px 20px; }
.pra-runs-title { font-size: 16px; font-weight: 700; }
.pra-runs-note { font-size: 13px; color: #5c5f6a; margin-bottom: 6px; }
</style>
"""

SEVERITY = {
    "Critical": ("#fde8e8", "#9b1c1c"),
    "Major": ("#fff1e0", "#9a4a00"),
    "Minor": ("#fef7d7", "#6f5300"),
    "No material concern": ("#e6f4ea", "#1e6b34"),
}
EVIDENCE = {
    "Explicit issue": ("#e8effa", "#1c4f9c"),
    "Missing information": ("#f1ecfa", "#5b3a99"),
    "Potential risk": ("#eef1f5", "#454852"),
}
VERDICT_COLOR = {"Proceed": "#1e6b34", "Proceed with conditions": "#9a4a00", "Rework": "#9b1c1c"}


def pill(text: str, colors: tuple[str, str]) -> str:
    bg, fg = colors
    return f'<span class="pra-pill" style="background:{bg};color:{fg}">{escape(text)}</span>'


def category_pill(text: str) -> str:
    return pill(text, ("#eef1f5", "#454852"))
