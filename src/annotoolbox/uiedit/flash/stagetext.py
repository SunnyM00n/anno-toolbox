"""A text field of the UI movie edited in place on the Fire page's stage (Qt): the double click, the editor over the
field and what a commit writes.

``CStageLabel`` is the preview's label; it tells where a double click landed in the picture. ``begin(window, x, y)``
opens the editor over the text field there (``textpick.area_at`` over the areas the renderer recorded) and a commit goes
through the window's own text edit, so it is one undo step of the movie's edit file; a field that shows a game text edits that text
(``textdock.CGameTextTools.begin``). docs/apps/ui-editor.md, "Editing a
text in place".
"""

from __future__ import annotations

from PySide6.QtCore import QRect, Signal
from PySide6.QtWidgets import QLabel

from ...flashui import textpick
from ...formats import feuread
from ...infra.i18n import tr
from .. import textoverlay


class CStageLabel(QLabel):
    """The stage's picture; ``edit_asked(x, y)`` is a double click in the picture's own pixels."""

    edit_asked = Signal(float, float)

    def picture_offset(self) -> tuple[float, float]:
        """Where the picture's top left lies in the label (it is centred, and never left of the label's edge)."""
        picture = self.pixmap()
        if picture is None or picture.isNull():
            return 0.0, 0.0
        ratio = picture.devicePixelRatio() or 1.0
        return (
            max((self.width() - picture.width() / ratio) / 2, 0.0),
            max((self.height() - picture.height() / ratio) / 2, 0.0),
        )

    def mouseDoubleClickEvent(self, event) -> None:  # Qt's name
        left, top = self.picture_offset()
        point = event.position()
        self.edit_asked.emit(point.x() - left, point.y() - top)


def begin(window, x: float, y: float) -> bool:
    """Open the editor over the text field under the picture point (x, y); whether one opened. The status line says why
    when none did (no field there, or a frame the shared canvas draws, which records no fields)."""
    if window.doc is None:
        return False
    area = textpick.area_at(window.m_texts, x, y)
    if area is None:
        window.statusBar().showMessage(tr("ui.no_text_here"))
        return False
    if area.line:  # the field shows a game text: that text is edited, not the movie's stand-in
        return window.m_game_texts.begin(area)
    try:
        current = feuread.read_edit_text(window.doc.m_defs[area.char_id]).text or ""
    except (KeyError, feuread.CFeuError, ValueError):
        window.statusBar().showMessage(tr("ui.no_text_here"))
        return False
    view = window.m_preview
    left, top = view.picture_offset()
    editor = textoverlay.CTextEditor(view, current, "", area.is_wrapping)
    box = QRect(round(left + area.left), round(top + area.top), round(area.width), round(area.height))
    textoverlay.place(editor, box, view.rect())
    editor.committed.connect(lambda text: commit(window, area.char_id, current, text))
    editor.start()
    return True


def commit(window, char_id: int, current: str, text: str) -> None:
    """The typed text into the movie's edit file as an edit of the field; nothing for an unchanged text."""
    if text != current:
        window._edit("text", char_id, {"text": text})
        window._draw()
