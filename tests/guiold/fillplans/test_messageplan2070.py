"""The character's message box: the speaker, the text, the buttons the message has and nothing of the harbour's."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import messageplan2070, registry

BUTTONS = [f"BUTTON_BOX/{name}" for name in messageplan2070.ALL_BUTTONS]
HEAD = [f"HEAD_RIGHT_BOX/{name}" for name in messageplan2070.HARBOUR_HEAD]
PATHS = [
    "NAME_LABEL",
    "RESIDENT_MOOD_ICON",
    "C_MESSAGEBOX/THIRDPARTY_MESSAGE_TEXT",
    *messageplan2070.NOT_A_MESSAGE,
    *HEAD,
    *BUTTONS,
]


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, "thirdpartymessage", game.parse(dialog(PATHS, {})), game.plan(**state))


def _visible(tree, name):
    return find(tree, name).props.get("VISIBLE")


def test_a_notice_names_its_speaker_and_shows_only_its_own_buttons(tmp_path):
    filled = _run(tmp_path, speaker=2330007, speaker_name="E.V.E.", message="Build it.", buttons=["close", "details"])
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert find(tree, "NAME_LABEL").props["TEXT"] == "E.V.E."
    assert find(tree, "RESIDENT_MOOD_ICON").props["ICONGUID"] == "2330007"
    assert _visible(tree, "RESIDENT_MOOD_ICON") == "1"
    assert find(tree, "THIRDPARTY_MESSAGE_TEXT").props["TEXT"] == "Build it."
    shown = [name for name in messageplan2070.ALL_BUTTONS if _visible(tree, name) == "1"]
    assert shown == ["THIRDPARTY_MESSAGE_CLOSE", "THIRDPARTY_MESSAGE_DETAILS"]
    assert {_visible(tree, name) for name in (*messageplan2070.HARBOUR_HEAD, *messageplan2070.NOT_A_MESSAGE)} == {"0"}


def test_a_question_has_yes_and_no(tmp_path):
    tree = _run(tmp_path, message="Deliver?", buttons=["yes", "no"]).dialog
    shown = [name for name in messageplan2070.ALL_BUTTONS if _visible(tree, name) == "1"]
    assert shown == ["THIRDPARTY_MESSAGE_YES", "THIRDPARTY_MESSAGE_NO"]
    assert "BUY_CITY_BUTTON_OFFSET" in messageplan2070.NOT_A_MESSAGE  # else it pushes the second button out


def test_a_speaker_without_a_line_has_no_message_box(tmp_path):
    tree = _run(tmp_path, speaker_name="Mr Thorne", buttons=["close"]).dialog
    assert _visible(tree, "C_MESSAGEBOX") == "0" and _visible(tree, "THIRDPARTY_MESSAGE_CLOSE") == "1"


def test_without_a_message_the_text_stays_a_placeholder_and_nothing_is_hidden(tmp_path):
    filled = _run(tmp_path)
    assert [(item.window, item.value) for item in filled.fills] == [("THIRDPARTY_MESSAGE_TEXT", None)]
