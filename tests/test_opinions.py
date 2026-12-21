"""V1.1 tests: more opinions from other models. No API calls."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from arena import opinions as op
from arena.models import display_name, load_models
from tests.test_referee import ARTIFACT
from tests.test_single import OneCallClient, single_reply

ROOT = Path(__file__).resolve().parent.parent


# --- The rules, as plain functions ------------------------------------------------

def test_model_list_puts_unasked_first_and_ignores_answers_after_an_edit():
    ids = ["claude", "gpt", "gemini"]
    assert op.model_order(ids, {"claude"}, edited=False) == ["gpt", "gemini", "claude"]
    assert op.model_order(ids, {"claude", "gpt"}, edited=False) == ["gemini", "claude", "gpt"]
    assert op.model_order(ids, {"claude", "gpt"}, edited=True) == ids


def test_option_labels_tick_answered_models_and_flag_missing_keys():
    assert op.option_label("Claude", True, False, True) == "✓ Claude"
    assert op.option_label("GPT", False, False, True) == "GPT"
    assert op.option_label("Claude", True, True, True) == "Claude"
    assert op.option_label("GPT", False, False, False, "OpenAI key") == "GPT (needs OpenAI key)"


def test_button_label_says_what_will_happen():
    assert op.button_label(False, False, False, "Claude") == "Roast it"
    assert op.button_label(True, False, False, "GPT") == "Get GPT's opinion"
    assert op.button_label(True, False, True, "GPT") == "Roast it again"
    assert op.button_label(True, True, False, "GPT") == "Roast it again"


def test_cost_line_and_hint():
    assert op.cost_line("GPT", False, "OpenAI key", True) == (
        "GPT · quick roast · 1 call · about 10 seconds · uses your OpenAI key · replaces GPT's current result")
    assert op.cost_line("Claude", True, None, False) == "Claude · deep roast · 5 calls · about 20 seconds"
    assert op.show_hint(True, False, True, True)
    assert not op.show_hint(True, False, False, True)   # a new model is picked: the button says so already
    assert not op.show_hint(True, True, True, True)     # text edited
    assert not op.show_hint(True, False, True, False)   # nobody left to ask


def test_agreement_summary_counts_ties_majorities_and_failures():
    assert op.agreement_summary({"Claude": "Rework"}) == "Only one opinion so far"
    assert op.agreement_summary({"Claude": "Rework", "GPT": "Proceed with conditions"}) == (
        "Split: Rework vs Proceed with conditions")
    assert op.agreement_summary({"Claude": "Rework", "GPT": "Proceed with conditions", "Gemini": "Rework"}) == (
        "2 of 3 say Rework")
    assert op.agreement_summary({"Claude": "Rework", "GPT": "Rework"}) == "All 2 say Rework"
    assert op.agreement_summary({"Claude": "Rework", "GPT": None}) == "Only one opinion so far"


def test_split_note_names_who_said_what_and_starts_with_the_outlier():
    assert op.split_note({"Claude": "Rework", "Gemini": "Rework"}, {}) is None
    note = op.split_note(
        {"Claude": "Rework", "GPT": "Proceed with conditions", "Gemini": "Rework"},
        {"Claude": "Keys vs setup.", "GPT": "Setup speed vs security.", "Gemini": "Failures."},
    )
    assert note.startswith("Claude and Gemini say Rework. GPT says Proceed with conditions.")
    assert note.endswith("Start with GPT's view. Its biggest tension: Setup speed vs security.")
    tie = op.split_note({"Claude": "Rework", "GPT": "Proceed with conditions"}, {"GPT": "Speed."})
    assert "Start with GPT's view" in tie  # on a tie, the more lenient view is the one to challenge


def clear_keys(monkeypatch):
    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(key, raising=False)


def test_models_come_from_the_config_file(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "claude-sonnet-5-5")
    clear_keys(monkeypatch)
    models = load_models()
    claude, gpt, gemini = models
    assert [m.id for m in models] == ["claude", "gpt", "gemini"]
    assert claude.model_id == "claude-sonnet-5-5"
    assert (gpt.provider, gpt.key_name, gpt.needs) == ("openai", "OPENAI_API_KEY", "OpenAI key")
    assert (gemini.provider, gemini.key_name, gemini.needs) == ("google", "GEMINI_API_KEY", "Gemini key")
    assert not gpt.available() and gpt.route is None
    assert display_name("gpt-6.2-sol", models) == "GPT"
    assert display_name("~google/gemini-pro-latest", models) == "Gemini Pro Latest"  # unknown: readable label
    assert display_name("claude-sonnet-5-5", models) == "Claude"


def test_direct_keys_come_first_and_openrouter_is_a_fallback(monkeypatch):
    clear_keys(monkeypatch)
    _, gpt, gemini = load_models()
    monkeypatch.setenv("OPENROUTER_API_KEY", "or")
    assert gpt.route == "openrouter" and gpt.model_id == "~openai/gpt-sol-latest" and gpt.via == "OpenRouter key"
    monkeypatch.setenv("OPENAI_API_KEY", "oa")
    assert gpt.route == "direct" and gpt.model_id == "gpt-6.2-sol" and gpt.via == "OpenAI key"
    monkeypatch.setenv("GEMINI_API_KEY", "gm")
    assert gemini.route == "direct" and gemini.model_id == "gemini-flash-latest"


def test_each_provider_gets_its_own_endpoint_and_length_setting(monkeypatch):
    from arena import llm
    monkeypatch.setenv("OPENAI_API_KEY", "oa")
    monkeypatch.setenv("GEMINI_API_KEY", "gm")
    openai_client = llm.provider_client("openai")
    assert str(openai_client._client.base_url).startswith("https://api.openai.com/v1")
    assert openai_client._limit == {"max_completion_tokens": 16000}  # newer OpenAI models reject max_tokens
    gemini_client = llm.provider_client("google")
    assert "generativelanguage.googleapis.com/v1beta/openai" in str(gemini_client._client.base_url)
    monkeypatch.delenv("OPENAI_API_KEY")
    try:
        llm.provider_client("openai")
        raise AssertionError("expected a missing-key error")
    except RuntimeError as e:
        assert "OPENAI_API_KEY" in str(e)


# --- The screen ---------------------------------------------------------------------

def model_box(at):
    return next(s for s in at.selectbox if s.label == "Model")


def page_text(at):
    return " ".join(m.value for m in at.markdown)


def test_asking_more_models_adds_opinions_and_compares_them(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    clear_keys(monkeypatch)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: OneCallClient([single_reply("Rework")]))
    others = iter([single_reply("Proceed with conditions"), single_reply("Rework")])
    asked = []
    monkeypatch.setattr("arena.llm.provider_client", lambda p: asked.append(p) or OneCallClient([next(others)]))

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.text_area[0].input(ARTIFACT).run()
    assert at.button[0].label == "Roast it"
    at.button[0].click().run()
    assert not at.exception
    assert model_box(at).options == ["GPT", "Gemini", "✓ Claude"]
    assert at.button[0].label == "Roast it again"
    assert "Only one opinion so far" in page_text(at) and "Want another opinion?" in page_text(at)

    model_box(at).set_value("gpt").run()
    assert at.button[0].label == "Get GPT's opinion"
    at.button[0].click().run()
    assert not at.exception
    assert "Split: Rework vs Proceed with conditions" in page_text(at)
    assert "GPT says Proceed with conditions" in page_text(at)

    model_box(at).set_value("gemini").run()
    at.button[0].click().run()
    assert "2 of 3 say Rework" in page_text(at)
    assert model_box(at).options == ["✓ Claude", "✓ GPT", "✓ Gemini"]
    boxes = at.sidebar.checkbox  # Your runs, newest first, all three ticked
    assert [b.label.split("**")[1] for b in boxes] == ["Gemini", "GPT", "Claude"] and all(b.value for b in boxes)
    assert asked == ["openai", "google"]  # direct keys, no OpenRouter

    at.text_area[0].input(ARTIFACT + " One more sentence.").run()
    assert "You changed the text" in page_text(at)
    assert at.button[0].label == "Roast it again"
    assert model_box(at).options == ["Claude", "GPT", "Gemini"]


def test_other_models_need_their_own_key(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    clear_keys(monkeypatch)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: OneCallClient([single_reply("Rework")]))
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.text_area[0].input(ARTIFACT).run()
    at.button[0].click().run()
    assert "Add your OpenAI key or Gemini key to compare with GPT and Gemini" in page_text(at)  # the hint still shows
    assert "GPT (needs OpenAI key)" in model_box(at).options and "Gemini (needs Gemini key)" in model_box(at).options
    model_box(at).set_value("gpt").run()
    assert at.button[0].disabled
    assert any("OPENAI_API_KEY" in i.value for i in at.info)


def test_clicking_a_critic_tile_opens_that_critic_in_the_critics_tab(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("arena.llm.client_from_env", lambda: OneCallClient([single_reply("Rework")]))
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.text_area[0].input(ARTIFACT).run()
    at.button[0].click().run()
    at.button(key="tilebtn_run_r-0001_gatekeeper").click().run()
    assert not at.exception
    assert at.session_state["inner_run_r-0001"] == "Critics"
    cards = [m.value for m in at.markdown if 'class="pra-card' in m.value]
    assert "pra-focus" in cards[0] and "The Gatekeeper" in cards[0]  # the clicked critic comes first
