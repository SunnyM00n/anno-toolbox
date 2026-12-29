"""The notice that the preview is being laid out, in the UI editor's status bar (Qt).

It is a label of its own beside the message, not the message itself: the message line holds what an edit or a command said
("Replace with our own" placed 1), and a layout that starts and ends after it must neither overwrite nor clear that.
``begin`` and ``waiting`` show the label, ``end`` hides it.
"""

from __future__ import annotations

from PySide6.QtWidgets import QLabel

from ..infra.i18n import tr


def _label(window) -> QLabel:
    found = getattr(window, "m_layout_label", None)
    if found is None:
        found = window.m_layout_label = QLabel()
        window.statusBar().addPermanentWidget(found)
        found.hide()
    return found


def begin(window) -> None:
    """A layout started."""
    label = _label(window)
    label.setText(tr("ui.laying_out_preview"))
    label.show()


def waiting(window) -> None:
    """An edit was asked for while a layout runs: it is made when the layout is done."""
    label = _label(window)
    label.setText(tr("ui.laying_out_preview_edit_made"))
    label.show()


def end(window) -> None:
    """The layout is done."""
    _label(window).hide()
