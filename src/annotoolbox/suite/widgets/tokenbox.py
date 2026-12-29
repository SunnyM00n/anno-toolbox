"""A text box that treats a game text's placeholders as tokens (Qt), for every app that edits a game text.

``CTokenBox`` marks each placeholder (``gamedata.texts.texttokens``) as a chip, takes one away whole on Backspace and Delete,
steps over it with the arrow keys and lets nothing be typed inside it; ``set_flagged`` marks the wrong ones.
``CTokenPicker`` is the list an editor offers placeholders from. docs/apps/text-editor.md, "Placeholders".
"""

from __future__ import annotations

from collections.abc import Collection

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QComboBox, QPlainTextEdit

from ...gamedata.texts import texttokens
from ..look import theme

CHIP_SHARE = 0.25  # [I] how much of the accent colour a chip's background takes: readable text, a visible token
_KEEP = QTextCursor.MoveMode.KeepAnchor
_units, _characters = texttokens.utf16_index, texttokens.text_index


class _CTokenMarks(QSyntaxHighlighter):
    """Draws the placeholders of the box as chips, the flagged ones underlined as wrong."""

    def __init__(self, document) -> None:
        super().__init__(document)
        self.m_flagged: frozenset[str] = frozenset()

    def highlightBlock(self, text: str) -> None:  # Qt's name
        colors = theme.colors()
        chip = QTextCharFormat()
        chip.setBackground(theme.mixed(colors["accent_text"], colors["bg"], CHIP_SHARE))
        wrong = QTextCharFormat(chip)
        wrong.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
        wrong.setUnderlineColor(QColor(colors["danger"]))
        for token in texttokens.tokens(text):
            start = _units(text, token.start)
            length = _units(text, token.end) - start
            self.setFormat(start, length, wrong if token.text in self.m_flagged else chip)


class CTokenBox(QPlainTextEdit):
    """A plain text box whose placeholders are edited as whole tokens."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self._m_marks = _CTokenMarks(self.document())

    def set_flagged(self, flagged: Collection[str]) -> None:
        """Mark these placeholders (as written) as wrong; the others are plain chips."""
        wanted = frozenset(flagged)
        if wanted != self._m_marks.m_flagged:
            self._m_marks.m_flagged = wanted
            self._m_marks.rehighlight()

    def insert_token(self, token: str) -> None:
        """Put ``token`` in at the caret (over the selection), never inside another placeholder."""
        self._keep_whole()
        self.textCursor().insertText(token)
        self.setFocus()

    def _range(self) -> tuple[str, int, int]:
        """The box's text and the selection (the caret: an empty one) as indexes into it."""
        text, cursor = self.toPlainText(), self.textCursor()
        return text, _characters(text, cursor.selectionStart()), _characters(text, cursor.selectionEnd())

    def _select(self, text: str, start: int, end: int) -> None:
        cursor = self.textCursor()
        cursor.setPosition(_units(text, start))
        cursor.setPosition(_units(text, end), _KEEP)
        self.setTextCursor(cursor)

    def _keep_whole(self) -> None:
        """Before text goes in: a selection is widened to whole placeholders, a caret inside one moves behind it."""
        text, start, end = self._range()
        if start != end:
            self._select(text, *texttokens.whole(text, start, end))
            return
        token = texttokens.inside(text, start)
        if token is not None:
            self._select(text, token.end, token.end)

    def _delete(self, is_forward: bool) -> None:
        """Backspace or Delete: what would go, widened to whole placeholders."""
        text, start, end = self._range()
        if start == end:
            start, end = (start, min(end + 1, len(text))) if is_forward else (max(start - 1, 0), end)
        start, end = texttokens.whole(text, start, end)
        self._select(text, start, end)
        self.textCursor().removeSelectedText()

    def _step_out(self, is_forward: bool, should_keep_anchor: bool) -> None:
        """After an arrow key: a caret that landed inside a placeholder goes on to its far end."""
        text, cursor = self.toPlainText(), self.textCursor()
        token = texttokens.inside(text, _characters(text, cursor.position()))
        if token is not None:
            mode = _KEEP if should_keep_anchor else QTextCursor.MoveMode.MoveAnchor
            cursor.setPosition(_units(text, token.end if is_forward else token.start), mode)
            self.setTextCursor(cursor)

    def keyPressEvent(self, event) -> None:  # Qt's name
        key = event.key()
        has_ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete) and not has_ctrl and not self.isReadOnly():
            self._delete(key == Qt.Key.Key_Delete)
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            super().keyPressEvent(event)
            self._step_out(key == Qt.Key.Key_Right, bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
            return
        if event.text() and event.text().isprintable() and not has_ctrl:
            self._keep_whole()
        super().keyPressEvent(event)

    def insertFromMimeData(self, source) -> None:  # Qt's name
        self._keep_whole()  # a paste goes in beside a placeholder, never into it
        super().insertFromMimeData(source)

    def mouseReleaseEvent(self, event) -> None:  # Qt's name
        super().mouseReleaseEvent(event)
        text, start, end = self._range()
        token = texttokens.inside(text, start) if start == end else None
        if token is not None:  # a click on a chip selects it whole
            self._select(text, token.start, token.end)


class CTokenPicker(QComboBox):
    """The placeholders an editor offers: ``picked(token)`` when one is chosen; the first row is the label."""

    picked = Signal(str)

    def __init__(self, label: str, parent=None) -> None:
        super().__init__(parent)
        self.m_label = label
        self.addItem(label)
        self.activated.connect(self._chosen)

    def set_tokens(self, first: list[str], rest: dict[str, str]) -> None:
        """``first``: the placeholders of the text itself, as written; ``rest``: a game's tag names with what the
        game says of each, offered below a line as ``[NAME]``."""
        self.clear()
        self.addItem(self.m_label)
        for token in dict.fromkeys(first):
            self.addItem(token, token)  # i18n: ok (a placeholder as the game writes it)
        if first and rest:
            self.insertSeparator(self.count())
        for name, description in rest.items():
            self.addItem(f"[{name}]", f"[{name}]")  # i18n: ok (a tag's name from the game's data)
            self.setItemData(self.count() - 1, description, Qt.ItemDataRole.ToolTipRole)
        self.setEnabled(self.count() > 1)

    def _chosen(self, index: int) -> None:
        token = self.itemData(index)
        self.setCurrentIndex(0)
        if token:
            self.picked.emit(str(token))
