"""The layout notice in the UI editor's status bar: it is a label of its own, so a message an edit left is neither overwritten
by a layout that starts nor cleared by one that ends."""

from __future__ import annotations

from tests.uiedit.uieditfakes import SCENE, open_scene, settle_window

from annotoolbox.infra.i18n import tr
from annotoolbox.uiedit import layoutnote


def test_a_layout_shows_its_notice_in_a_label_and_leaves_the_message_alone(window):
    open_scene(window, SCENE)
    settle_window(window)
    window.statusBar().showMessage("an edit said this")
    layoutnote.begin(window)
    assert window.m_layout_label.text() == tr("ui.laying_out_preview")
    assert window.statusBar().currentMessage() == "an edit said this"
    layoutnote.waiting(window)
    assert window.m_layout_label.text() == tr("ui.laying_out_preview_edit_made")
    layoutnote.end(window)
    assert window.m_layout_label.isHidden() and window.statusBar().currentMessage() == "an edit said this"


def test_a_message_survives_the_layout_a_redraw_runs(window):
    open_scene(window, SCENE)
    settle_window(window)
    window.statusBar().showMessage("kept")
    window._redraw()
    settle_window(window)
    assert window.statusBar().currentMessage() == "kept" and window.m_layout_label.isHidden()
