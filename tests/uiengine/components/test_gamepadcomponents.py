"""The pad's components, ``DynamicWidgetRemoval`` and the prompt widget's press."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine import playinput
from annotoolbox.uiengine.components import gamepad, interactions, removal

PROMPT, CURSOR, INPUT, GONE = 2, 3, 4, 5


def test_a_prompt_is_used_where_its_flag_is_set_and_names_its_text():
    shown = hit("Prompt", {(PROMPT, gamepad.TEXT): 1234, (PROMPT, gamepad.SHOW): True})
    assert gamepad.is_shown(shown, PROMPT) and gamepad.text_id(shown, PROMPT) == "1234"
    assert not gamepad.is_shown(hit("Prompt"), PROMPT)
    assert gamepad.text_id(hit("Prompt"), PROMPT) == ""


def test_the_pad_takes_the_nearest_prompt_with_its_flag_set_from_the_focused_widget_outwards(carries):
    carries("Prompt", {gamepad.PROMPT: PROMPT})
    carries("Inner", {gamepad.PROMPT: PROMPT})
    outer = hit("Prompt", {(PROMPT, gamepad.TEXT): 1, (PROMPT, gamepad.SHOW): True})
    inner = hit("Inner", {(PROMPT, gamepad.TEXT): 2, (PROMPT, gamepad.SHOW): True}, parent=outer.trail)
    off = hit("Inner", {(PROMPT, gamepad.TEXT): 3}, parent=outer.trail)
    ctx = SimpleNamespace(m_language="en", m_files=SimpleNamespace(text_of=lambda text_id, language: f"line {text_id}"))
    session, frame = interactions.SSession(), frame_of(outer, inner)
    assert interactions.prompt_note(ctx, frame, session, inner.trail) == "line 2"
    assert (
        interactions.prompt_note(ctx, frame, session, outer.trail) == "line 1"
    )  # the focus's ancestors count, not its children
    assert interactions.prompt_note(ctx, frame_of(outer, off), interactions.SSession(), off.trail) == "line 1"
    assert interactions.prompt_note(ctx, frame, session, None) == ""
    assert interactions.prompt_note(ctx, frame_of(hit("Plain")), interactions.SSession(), (("Plain", None),)) == ""


def test_the_prompts_button_feedback_is_the_key_of_its_entry_in_the_pad_strip(carries):
    carries("Prompt", {gamepad.PROMPT: PROMPT})
    values = {(PROMPT, gamepad.TEXT): 7, (PROMPT, gamepad.SHOW): True, (PROMPT, gamepad.FEEDBACK): 0x5E20ED78}
    keyed = hit("Prompt", values)
    assert gamepad.feedback(keyed, PROMPT) == 0x5E20ED78 and gamepad.feedback(hit("Prompt"), PROMPT) == 0
    ctx = SimpleNamespace(m_language="en", m_files=SimpleNamespace(text_of=lambda text_id, language: f"line {text_id}"))
    note = interactions.prompt_note(ctx, frame_of(keyed), interactions.SSession(), keyed.trail)
    assert note.startswith("line 7 ") and "5e20ed78" in note


def test_the_cursor_is_interactive_over_an_enabled_handler_disabled_over_a_disabled_one_else_default():
    handler = {"on": True, "off": False}

    def state(*names):
        return gamepad.cursor_state([hit(name) for name in names], lambda found: handler.get(found.element.name))

    assert state() == gamepad.DEFAULT
    assert state("plain") == gamepad.DEFAULT
    assert state("on") == gamepad.INTERACTIVE
    assert state("on", "off") == gamepad.DISABLED  # the topmost handler decides
    assert state("off", "plain") == gamepad.DISABLED


def test_pad_mode_gives_each_cursor_the_state_of_the_widget_under_it(carries):
    mouse = playinput.MOUSE[0]
    carries("Cursor", {gamepad.CURSOR: CURSOR})
    carries("Button", {mouse: 9}, kinds={"mouse"})
    over = hit("Cursor", at=(10.0, 10.0), size=(20.0, 20.0))
    button = hit("Button", {(9, playinput.MOUSE_ENABLED): True}, at=(0.0, 0.0))
    other = hit("Cursor", at=(500.0, 500.0), size=(20.0, 20.0))
    found = interactions.pad_values(None, frame_of(button, over), interactions.SSession())
    assert found[over.trail] == {(CURSOR, gamepad.STATE): gamepad.INTERACTIVE}
    assert interactions.pad_values(None, frame_of(button, other), interactions.SSession())[other.trail] == {
        (CURSOR, gamepad.STATE): gamepad.DEFAULT
    }


def test_a_widget_that_consumes_the_pad_swallows_it_only_while_focused(carries):
    carries("Modal", {gamepad.INPUT: INPUT})
    modal = hit("Modal", {(INPUT, gamepad.CONSUME): True})
    frame = frame_of(modal, hit("Plain", at=(200.0, 0.0)))
    assert interactions.consumes_pad(None, frame, modal.trail)
    assert not interactions.consumes_pad(None, frame, (("Plain", None),))
    assert not interactions.consumes_pad(None, frame, None)
    assert not gamepad.consumes(hit("Modal"), INPUT)


def test_a_removal_fires_its_start_event_and_leaves_when_told():
    assert removal.begin(GONE) == {(GONE, removal.START_REMOVING): True}
    assert not removal.is_done(hit("Item"), GONE)
    assert removal.is_done(hit("Item", {(GONE, removal.COMPLETED): True}), GONE)


def test_a_prompt_widget_fires_its_trigger_when_released(carries):
    carries("Key", kinds={"prompt"})
    key = hit("Key")
    assert playinput.press_values(None, key, True) == {(gamepad.TRIGGER,): True}
    assert playinput.press_values(None, key, False) == {}
    assert playinput.reacts(None, key)
