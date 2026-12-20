"""A label of the old interface's stage edited in place (Qt): which text a double click means, the editor over it and
what a commit writes.

``begin(page, x, y)`` opens the editor over the topmost text under a stage point; ``target(node)`` is the decision (a
text of the game's texts is not written here, a stored text is). A commit is the page's ``edit_text``, one step of its
undo stack. docs/apps/ui-editor.md, "Editing a text in place".
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRect

from ..infra.i18n import tr
from ..uiedit import textoverlay
from . import placed
from .gui2070 import text_setting


@dataclass(frozen=True)
class STextTarget:
    """What a text edit on a label would be: ``kind`` is ``line`` (the id of a line of the game's texts, ``ident``),
    ``stored`` (the label's own ``TEXT``) or ``none`` (the label cannot be edited, ``ident`` empty)."""

    kind: str
    ident: str = ""


def target(node) -> STextTarget:
    """The edit a label allows: the id its text is (``TEXTSETTING``'s first, as the game reads it), else a stored text
    on a widget the file gives a ``UNIQUEID`` (the edit names a widget by it)."""
    widget = node.widget
    named = text_setting(node.props).get("TEXTGUID")
    if named not in (None, ""):
        return STextTarget("line", str(named)) if str(named).isdigit() else STextTarget("none")
    stored = node.props.get("TEXT")
    if isinstance(stored, str) and stored.isdigit() and int(stored) > 0:
        return STextTarget("line", stored)
    if widget.uid is None or not isinstance(stored, str):
        return STextTarget("none")
    return STextTarget("stored")


def begin(page, x: float, y: float) -> bool:
    """Open the editor over the text under the stage point (x, y); whether one opened. The page says why when none
    did (no text there, a line of the game's texts, a widget the edit cannot name)."""
    stage = page.m_stage
    if stage.m_root is None or page.m_is_playing:
        return False
    if not page.m_is_editable:
        page.message.emit(tr("ui.old_edit_only_2070"))
        return False
    zoom, left, top = stage._scale()
    entries = [entry for entry in placed.frame_of(stage.m_root) if entry.node.text]
    node = placed.pick(entries, (x - left) / zoom, (y - top) / zoom)
    if node is None:
        page.message.emit(tr("ui.no_text_here"))
        return False
    found = target(node)
    if found.kind == "line":
        page.message.emit(tr("ui.text_line_needs_texts_app", id=found.ident))
        return False
    if found.kind == "none":
        page.message.emit(tr("ui.old_text_not_editable"))
        return False
    entry = next(item for item in entries if item.node is node)
    rect = entry.drawn
    box = QRect(round(left + rect[0] * zoom), round(top + rect[1] * zoom), round(rect[2] * zoom), round(rect[3] * zoom))
    editor = textoverlay.CTextEditor(stage, node.text, "", False)
    textoverlay.place(editor, box, stage.rect())
    editor.committed.connect(lambda text: commit(page, node, text))
    editor.start()
    return True


def commit(page, node, text: str) -> None:
    """The typed text into the page's edit as the widget's ``TEXT``; nothing for an unchanged one, a note for one
    of digits (the game reads it as the id of a line)."""
    if text == node.text:
        return
    if text.isdigit():
        page.message.emit(tr("ui.old_text_is_a_number"))
        return
    page.edit_text(node, text)
