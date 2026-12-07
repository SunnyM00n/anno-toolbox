"""Play mode's text entry through the controller (Qt, no window): a text field takes the focus, the keys type into it,
Enter accepts it, and a search box keeps its text apart (docs/ui-editor.md "Play mode")."""

from __future__ import annotations

import os
from types import SimpleNamespace

import pytest
from tests.uiengine.entryfakes import placed

from annotoolbox.uiengine import playinput, textentry

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

QtCore = pytest.importorskip("PySide6.QtCore")
QtGui = pytest.importorskip("PySide6.QtGui")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
Qt = QtCore.Qt


class _Window(QtCore.QObject):
    """What the controller reads of the UI window: the placed frame, nothing that lays out."""

    doc = None
    game = None
    _m_is_placing = False
    m_frame = m_ctx = None

    def __init__(self, ctx, frame) -> None:
        super().__init__()
        self.m_ctx, self.m_frame = ctx, frame
        self.preview = SimpleNamespace(update=lambda: None)

    def statusBar(self):
        return SimpleNamespace(showMessage=lambda _text: None)


@pytest.fixture
def controller(tmp_path):
    from annotoolbox.uiedit import playmode

    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    ctx, frame, _files = placed(tmp_path)
    window = _Window(ctx, frame)
    play = playmode.CPlayController(window)
    play.m_active = True
    play.m_window = window
    return play, {hit.element.name: hit.trail for hit in frame.hits}


def _press(key, text="", modifiers=Qt.KeyboardModifier.NoModifier):
    return QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, key, modifiers, text)


def _text(play, trail, path=(textentry.TEXT,)):
    return play.m_state.value("", trail, path)


def test_keys_type_into_the_focused_text_field_and_the_caret_edits(controller):
    play, trails = controller
    play._focus_to(trails["Name"])
    for key, text in ((Qt.Key.Key_A, "a"), (Qt.Key.Key_B, "b"), (Qt.Key.Key_C, "c")):
        assert play.key(_press(key, text))
    assert _text(play, trails["Name"]) == "abc"
    play.key(_press(Qt.Key.Key_Left))
    play.key(_press(Qt.Key.Key_Backspace))
    assert _text(play, trails["Name"]) == "ac" and play.m_edit.caret == 1
    play.key(_press(Qt.Key.Key_A, "", Qt.KeyboardModifier.ControlModifier))
    play.key(_press(Qt.Key.Key_X, "x"))
    assert _text(play, trails["Name"]) == "x"


def test_the_fields_own_clipboard_and_the_word_keys_and_insert_work(controller):
    play, trails = controller
    play._focus_to(trails["Name"])
    ctrl, shift = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier
    for char in "one two":
        play.key(_press(getattr(Qt.Key, f"Key_{char.upper()}") if char != " " else Qt.Key.Key_Space, char))
    play.key(_press(Qt.Key.Key_Left, "", ctrl))  # to the start of "two"
    play.key(_press(Qt.Key.Key_Right, "", ctrl | shift))
    play.key(_press(Qt.Key.Key_C, "", ctrl))  # the field's own clipboard: no flag needed
    play.key(_press(Qt.Key.Key_End))
    play.key(_press(Qt.Key.Key_V, "", ctrl))
    assert _text(play, trails["Name"]) == "one twotwo"
    play.key(_press(Qt.Key.Key_Home))
    play.key(_press(Qt.Key.Key_Insert))
    play.key(_press(Qt.Key.Key_X, "x"))
    assert _text(play, trails["Name"]) == "xne twotwo" and play.m_is_overwriting
    play.key(_press(Qt.Key.Key_C, "", ctrl | shift))  # the system clipboard: only with AllowSystemClipboard
    assert QtGui.QGuiApplication.clipboard().text() != "xne twotwo"


def test_a_released_delete_button_empties_the_search_box(controller):
    play, trails = controller
    play._focus_to(trails["Filter"])
    play.key(_press(Qt.Key.Key_Q, "q"))
    frame = play.m_window.m_frame
    hit = playinput.by_trail(frame, trails["Filter"])
    released = SimpleNamespace(**{name: getattr(hit, name) for name in ("matrix", "size", "trail", "scope", "element", "clips")},
                               values={**hit.values, (textentry.DELETE_RELEASED,): True})  # fmt: skip
    frame.hits[frame.hits.index(hit)] = released
    play.frame_shown()
    assert _text(play, trails["Filter"], (textentry.SEARCH_TEXT,)) == "" and play.m_edit.text == ""


def test_enter_accepts_the_text_and_lets_go_of_the_focus_unless_it_keeps_it(controller):
    play, trails = controller
    play._focus_to(trails["Name"])
    play.key(_press(Qt.Key.Key_A, "a"))
    assert play.key(_press(Qt.Key.Key_Return))
    assert play.m_pulse == {trails["Name"]: {(textentry.ACCEPT,): True}}
    assert play.m_focus is None and play.m_edit is None
    assert (textentry.ACCEPT,) in play._passing()[trails["Name"]]  # the event is held for the layout


def test_losing_the_focus_accepts_the_text_too(controller):
    play, trails = controller
    play._focus_to(trails["Name"])
    play.key(_press(Qt.Key.Key_A, "a"))
    play._focus_to(None)
    assert play.m_pulse == {trails["Name"]: {(textentry.ACCEPT,): True}} and play.m_edit is None


def test_a_search_box_keeps_its_text_in_search_text_and_shows_the_delete_button(controller):
    play, trails = controller
    play._focus_to(trails["Filter"])
    assert _text(play, trails["Filter"], (textentry.SEARCH_FOCUSED,)) is True
    play.key(_press(Qt.Key.Key_Q, "q"))
    assert _text(play, trails["Filter"], (textentry.SEARCH_TEXT,)) == "q"
    assert _text(play, trails["Filter"], (textentry.DELETE_VISIBLE,)) is True
    assert play.key(_press(Qt.Key.Key_Return)) and play.m_edit is not None  # no accept event: it stays
    play._focus_to(None)
    assert _text(play, trails["Filter"], (textentry.SEARCH_FOCUSED,)) is False


def _listing(play, trail, entries):
    """The search box ``trail`` as the game lists ``entries`` in it."""
    frame = play.m_window.m_frame
    hit = playinput.by_trail(frame, trail)
    listed = SimpleNamespace(**{name: getattr(hit, name) for name in ("matrix", "size", "trail", "scope", "element", "clips")},
                             values={**hit.values, (textentry.SEARCH_ENTRIES,): entries})  # fmt: skip
    frame.hits[frame.hits.index(hit)] = listed


def test_a_search_boxs_up_and_down_are_taken_and_choose_among_its_entries(controller):
    play, trails = controller
    play._focus_to(trails["Filter"])
    _listing(play, trails["Filter"], ["a", "b", "c"])
    assert play.key(_press(Qt.Key.Key_Down)) and play.m_pick == 0
    assert play.key(_press(Qt.Key.Key_Down)) and play.m_pick == 2  # as read, Down goes back too
    assert play.key(_press(Qt.Key.Key_Up)) and play.m_pick == 1
    play.key(_press(Qt.Key.Key_Q, "q"))
    assert play.m_pick is None  # a new text lists the entries anew
    assert play.key(_press(Qt.Key.Key_Return)) and play.m_edit is not None


def test_up_and_down_in_a_one_line_field_are_left_to_the_focus_rules_and_a_multiline_one_moves_a_line(controller):
    play, trails = controller
    play._focus_to(trails["Name"])
    play.m_pulse = {}
    assert play._vertical(play.m_edit, False, False) is False  # no pick, no line move
    play.m_rules = textentry.SRules(is_multiline=True)
    play.m_edit = textentry.SEdit("ab\ncd", 4)
    assert play.key(_press(Qt.Key.Key_Up)) and play.m_edit.caret == 1
    assert play.key(_press(Qt.Key.Key_End, "", Qt.KeyboardModifier.ControlModifier)) and play.m_edit.caret == 5


def test_a_text_fields_right_at_the_end_runs_the_accept_step_and_elsewhere_moves_the_caret(controller):
    play, trails = controller
    play._focus_to(trails["Name"])
    play.key(_press(Qt.Key.Key_A, "a"))
    play.key(_press(Qt.Key.Key_B, "b"))
    play.key(_press(Qt.Key.Key_Left))
    assert play.key(_press(Qt.Key.Key_Right)) and play.m_edit is not None and play.m_edit.caret == 2
    assert play.key(_press(Qt.Key.Key_Right))
    assert play.m_pulse == {trails["Name"]: {(textentry.ACCEPT,): True}} and play.m_edit is None


def test_a_press_on_a_field_focuses_it_and_a_press_elsewhere_takes_the_focus_away(controller):
    play, trails = controller
    field = playinput.by_trail(play.m_window.m_frame, trails["Name"])
    play._press_text(field)
    assert play.m_focus == trails["Name"] and play.m_edit is not None
    play._press_text(None)
    assert play.m_focus is None and play.m_edit is None
