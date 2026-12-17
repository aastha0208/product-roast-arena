"""Rules for asking several models about the same text (V1.1).

Plain functions with no Streamlit, so every rule in the V1.1 spec can be tested.
"""

from collections.abc import Mapping, Sequence

from .schemas import VERDICT_ORDER, ReviewRun


def verdict_of(run: ReviewRun) -> str | None:
    """The verdict shown to the user, or None if The Referee did not answer."""
    return run.verdict_shown if run.referee and run.referee.status == "ok" else None


def model_order(ids: Sequence[str], answered: set[str], edited: bool) -> list[str]:
    """Unasked models first, then answered ones. After an edit nothing counts as answered."""
    if edited:
        return list(ids)
    return [i for i in ids if i not in answered] + [i for i in ids if i in answered]


def option_label(name: str, is_answered: bool, edited: bool, available: bool, needs: str = "API key") -> str:
    label = ("✓ " if is_answered and not edited else "") + name
    return label if available else f"{label} (needs {needs})"


def button_label(has_results: bool, edited: bool, picked_answered: bool, picked_name: str) -> str:
    if not has_results:
        return "Roast it"
    if edited or picked_answered:
        return "Roast it again"
    return f"Get {picked_name}'s opinion"


def cost_line(name: str, deep: bool, via: str | None, replaces: bool) -> str:
    """via: the key this roast uses, named when it is not the main Anthropic key."""
    parts = [name, "deep roast · 5 calls · about 20 seconds" if deep else "quick roast · 1 call · about 10 seconds"]
    if via:
        parts.append(f"uses your {via}")
    if replaces:
        parts.append(f"replaces {name}'s current result")
    return " · ".join(parts)


def show_hint(has_results: bool, edited: bool, picked_answered: bool, unasked_left: bool) -> bool:
    """'Want another opinion?' appears only while it can help."""
    return has_results and not edited and picked_answered and unasked_left


def _groups(verdicts: Mapping[str, str | None]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for name, verdict in verdicts.items():
        if verdict:
            groups.setdefault(verdict, []).append(name)
    return groups


def agreement_summary(verdicts: Mapping[str, str | None]) -> str:
    """verdicts: model name -> verdict (None if it did not answer), in display order."""
    groups = _groups(verdicts)
    answered = sum(len(names) for names in groups.values())
    if answered == 0:
        return "No verdicts yet"
    if answered == 1:
        return "Only one opinion so far"
    if len(groups) == 1:
        return f"All {answered} say {next(iter(groups))}"
    sizes = sorted((len(n) for n in groups.values()), reverse=True)
    if sizes[0] == sizes[1]:
        tied = [v for v, n in groups.items() if len(n) == sizes[0]]
        return "Split: " + " vs ".join(tied)
    top = max(groups, key=lambda v: len(groups[v]))
    return f"{len(groups[top])} of {answered} say {top}"


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def split_note(verdicts: Mapping[str, str | None], tensions: Mapping[str, str]) -> str | None:
    """Who said what, then the view to look at first. None when everyone agrees."""
    groups = _groups(verdicts)
    if len(groups) < 2:
        return None
    said = " ".join(f"{_join(n)} {'says' if len(n) == 1 else 'say'} {v}." for v, n in groups.items())
    # Look first at the smallest group; on a tie, the more lenient verdict (it is the one to challenge).
    outlier = min(groups, key=lambda v: (len(groups[v]), VERDICT_ORDER.index(v)))
    who = groups[outlier][0]
    tension = tensions.get(who)
    if not tension:
        return said
    return f"{said} Start with {who}'s view. Its biggest tension: {tension}"
