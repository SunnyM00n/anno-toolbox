"""Typing in Play mode (Qt): the text field or search box that has the keyboard's focus, over ``uiengine.textentry``'s
rules. ``CPlayTyping`` is the part of ``playmode.CPlayController`` that starts and ends an edit, takes the keys
(``_type``) and hands what typing changed to the widget; the controller owns the edit's state (``m_edit``,
``m_edit_trail``, ``m_rules``, ``m_clipboard``, ``m_is_overwriting``, ``m_pick``, ``m_pulse``).
docs/apps/ui-editor.md "Play mode".
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

from ..uiengine import playinput, textentry
from ..uiengine.playinput import SOutcome

TEXT_MOVES = {Qt.Key.Key_Left: "Left", Qt.Key.Key_Right: "Right", Qt.Key.Key_Home: "Home", Qt.Key.Key_End: "End"}


class CPlayTyping:
    """The typing methods of the Play mode controller (a mixin: the state lives in the controller)."""

    m_window: Any  # what the controller owns and this part reads
    m_focus: Any
    _apply: Callable[..., None]
    _follow: Callable[[], None]
    _focus_to: Callable[[Any], None]

    def _press_text(self, hit) -> None:
        """A press: it focuses the text field or search box it landed on, and one elsewhere takes the focus away."""
        kinds = playinput.kinds(self.m_window.m_ctx, hit) if hit is not None else frozenset()
        if hit is not None and kinds & {"textfield", "search"}:
            if hit.trail != self.m_focus:
                self._focus_to(hit.trail)
        elif self.m_edit_trail is not None:
            self._focus_to(None)

    def _text_focus(self, trail) -> None:
        """The focus went to ``trail``: a text field that had it accepts what was typed, one that takes it starts an edit
        with the caret at the end."""
        if self.m_edit_trail is not None and self.m_edit_trail != trail:
            self._edit_end()
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        hit = playinput.by_trail(frame, trail) if trail is not None else None
        kinds = playinput.kinds(ctx, hit) if hit is not None else frozenset()
        if hit is None or not kinds & {"textfield", "search"} or trail == self.m_edit_trail:
            return
        is_search = "search" in kinds
        self.m_pick = None
        values = hit.values
        self.m_rules = textentry.rules(is_search, lambda uid, default: values.get((uid,), default))
        held = values.get((textentry.SEARCH_TEXT if is_search else textentry.TEXT,), "")
        self.m_edit_trail, self.m_edit = trail, textentry.begin(held if isinstance(held, str) else "", self.m_rules)
        self._keep(trail, textentry.focus_values(self.m_rules, True))

    def _edit_end(self, is_accepting: bool = True) -> None:
        """The field lost the focus: a text field fires ``AcceptTextInput`` where it accepts on lost focus."""
        trail, rule = self.m_edit_trail, self.m_rules
        self.m_edit, self.m_edit_trail, self.m_pick = None, None, None
        if trail is None:
            return
        self._keep(trail, textentry.focus_values(rule, False))
        if is_accepting and not rule.is_search and rule.is_accepting_on_lost:
            self._accept(trail)

    def _keep(self, trail, values: dict) -> None:
        if values:
            self._apply(SOutcome(kept=[(trail, path, held) for path, held in values.items()]))

    def _accept(self, trail) -> None:
        """``AcceptTextInput`` fires on the field (a momentary event: the next key or press ends it)."""
        self.m_pulse = {trail: {(textentry.ACCEPT,): True}}
        self._follow()

    def _type(self, event) -> bool:
        """A key in the text field being edited: typing (Insert switches to overwriting), the caret's moves (Ctrl+Left
        and Ctrl+Right jump over a word, Shift selects), Backspace and Delete, Enter, the field's own clipboard on
        Ctrl+C, X and V and the system clipboard on Ctrl+Shift+C and V where ``AllowSystemClipboard`` is on, Ctrl+A;
        Up and Down (a search box's entry choice, a multiline field's lines); False for a key the field leaves to the
        focus rules (Tab, and Up and Down of a one-line field)."""
        edit, key = self.m_edit, event.key()
        if edit is None:
            return False
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            return self._enter()
        if key == Qt.Key.Key_Escape:
            return True  # the field consumes an Escape that nothing else took
        if key == Qt.Key.Key_Insert:
            self.m_is_overwriting = not self.m_is_overwriting
            return True
        modifiers = event.modifiers()
        is_shift, is_ctrl = (
            bool(modifiers & Qt.KeyboardModifier.ShiftModifier),
            bool(modifiers & Qt.KeyboardModifier.ControlModifier),
        )
        if key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            return self._vertical(edit, key == Qt.Key.Key_Up, is_shift)
        if key == Qt.Key.Key_Right and not (is_shift or is_ctrl or self.m_rules.is_search):
            if edit.caret == len(edit.text) and edit.anchor in (None, edit.caret):
                self._accepted()  # a text field's Right at the end runs Enter's accept step [I: not known]
                return True
        found = self._edit_key(edit, key, is_shift, is_ctrl, event.text())
        if found is None:
            return False
        self._edited(*found)
        return True

    def _edit_key(self, edit: textentry.SEdit, key, is_shift_held: bool, is_ctrl_held: bool, typed: str):
        """(the new state, whether a character was refused) a key gives the edit, None for a key it does not take."""
        rule = self.m_rules
        if key in TEXT_MOVES:
            if is_ctrl_held and key in (Qt.Key.Key_Left, Qt.Key.Key_Right) and not rule.is_search:
                return textentry.jump(edit, key == Qt.Key.Key_Right, is_shift_held), False
            return textentry.move(edit, TEXT_MOVES[key], is_shift_held, is_ctrl_held), False
        if key == Qt.Key.Key_Backspace and is_ctrl_held and not rule.is_search:
            return textentry.cut_word(edit), False
        if key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            return textentry.erase(edit, key == Qt.Key.Key_Delete), False
        if is_ctrl_held and key == Qt.Key.Key_A:
            return textentry.select_all(edit), False
        if is_ctrl_held and key in (Qt.Key.Key_C, Qt.Key.Key_X, Qt.Key.Key_V):
            return self._clip(edit, key, is_shift_held)
        if typed and not is_ctrl_held:
            return textentry.insert(edit, rule, typed, self.m_is_overwriting)
        return None

    def _clip(self, edit: textentry.SEdit, key, is_shift_held: bool):
        """Ctrl+C, X, V: the field's own clipboard; with Shift (C and V) the system's, which a field uses only where
        ``AllowSystemClipboard`` is on: it copies the whole text and pastes trimmed of blanks and line breaks."""
        rule = self.m_rules
        if is_shift_held and key != Qt.Key.Key_X:
            if not rule.is_clipboard:
                return edit, False
            system = QGuiApplication.clipboard()
            if key == Qt.Key.Key_C:
                system.setText(edit.text)
                return edit, False
            return textentry.insert(edit, rule, system.text().strip(" \t\r\n"))
        if key == Qt.Key.Key_V:
            return textentry.insert(edit, rule, self.m_clipboard)
        self.m_clipboard = textentry.selected(edit) or self.m_clipboard
        cut = key == Qt.Key.Key_X and textentry.selected(edit)
        return (textentry.erase(edit, False) if cut else edit), False

    def _enter(self) -> bool:
        """Enter: a new line in a multiline field, else the text is accepted and the field lets go of the focus unless
        ``KeepFocusOnEnterKey``; a search box has no accept event and keeps the focus."""
        rule, edit, trail = self.m_rules, self.m_edit, self.m_edit_trail
        if edit is None or trail is None:
            return True
        if rule.is_multiline:
            self._edited(*textentry.insert(edit, rule, "\n"))
        elif not rule.is_search:  # a search box takes Enter for its first selected entry (not modelled: not known)
            self._accepted()
        return True

    def _accepted(self) -> None:
        """The accept step of a text field: ``AcceptTextInput`` fires and the focus goes unless ``KeepFocusOnEnterKey``."""
        self._accept(self.m_edit_trail)
        if not self.m_rules.is_keeping_focus:
            self._edit_end(is_accepting=False)
            self._focus_to(None)

    def _vertical(self, edit: textentry.SEdit, is_up: bool, is_shift_held: bool) -> bool:
        """Up or Down in the field being edited: a search box chooses among the entries it lists (``textentry.pick``;
        taken while it has the keyboard), a multiline field moves a line, another field leaves the key to the focus
        rules; True when taken."""
        rule = self.m_rules
        if rule.is_search:
            trail = self.m_edit_trail
            hit = playinput.by_trail(self.m_window.m_frame, trail) if trail is not None else None
            entries = hit.values.get((textentry.SEARCH_ENTRIES,)) if hit is not None else None
            count = len(entries) if isinstance(entries, (list, tuple)) else 0
            self.m_pick = textentry.pick(self.m_pick, count, "Up" if is_up else "Down")
            self.m_window.preview.update()
            return True
        if not rule.is_multiline:
            return False
        self.m_edit = textentry.move_line(edit, is_up, is_shift_held)
        self.m_window.preview.update()
        return True

    def _edited(self, new: textentry.SEdit, is_refused: bool) -> None:
        """Take a new state of the edit: what typing changed goes to the widget (and a two-way binding's setting)."""
        old, self.m_edit = self.m_edit, new
        if old is not None and old.text != new.text:
            self.m_pick = None  # the entries are listed anew
        ctx, frame = self.m_window.m_ctx, self.m_window.m_frame
        hit = playinput.by_trail(frame, self.m_edit_trail) if self.m_edit_trail is not None else None
        if hit is not None and (old is None or old.text != new.text or is_refused):
            out = SOutcome()
            for path, held in textentry.values(self.m_rules, new, is_refused).items():
                playinput.write(ctx, frame, hit, path, held, out)
            self._apply(out)
        self.m_window.preview.update()
