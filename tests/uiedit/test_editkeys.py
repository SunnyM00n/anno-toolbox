"""The UI editor's keyboard model (``uiedit.editkeys`` with the preview's keys), offscreen on synthetic files: the
arrows move the selection, Tab goes to the element beside it, elements are copied, cut and pasted, the element keys
act only in the canvas and the Outline, a file is gone to by its name, every file with edits is kept at once."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QDialog
from tests.uiedit.uieditfakes import INNER, OUTER, SCENE, open_scene, settle_window, title_element
from tests.uiengine.docfakes import add_group

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.suite.shell import accesskeys
from annotoolbox.suite.widgets import widgets
from annotoolbox.uiedit import editkeys, previewpick
from annotoolbox.uiengine import elements


def _key(view, key, modifiers=Qt.KeyboardModifier.NoModifier, kind=QEvent.Type.KeyPress) -> None:
    QApplication.sendEvent(view, QKeyEvent(kind, key, modifiers))


def _opened(window, key: str = SCENE) -> None:
    open_scene(window, key)
    settle_window(window)


def _names(window) -> list[str]:
    return [element.name for element in elements.tree(window.doc.m_root).walk()]


def test_the_arrow_keys_move_the_selection_by_one_unit_and_by_ten_with_shift(window):
    _opened(window)
    window._pick(title_element(window))
    x, y, z = fields.get(title_element(window).node, "Position")
    view = window.preview
    _key(view, Qt.Key.Key_Right)
    _key(view, Qt.Key.Key_Down, Qt.KeyboardModifier.ShiftModifier)
    _key(view, Qt.Key.Key_Left, Qt.KeyboardModifier.ShiftModifier)
    _key(view, Qt.Key.Key_Up)
    settle_window(window)
    assert fields.get(title_element(window).node, "Position") == (x + 1 - 10, y + 10 - 1, z)
    window.undo()
    settle_window(window)
    assert fields.get(title_element(window).node, "Position")[1] == y + 10  # each press is a step of its own
    window._pick(None)
    before = [fields.get(element.node, "Position") for element in window.m_top.walk() if element.kind != "template"]
    _key(view, Qt.Key.Key_Right)  # nothing selected: nothing moves
    settle_window(window)
    assert [fields.get(e.node, "Position") for e in window.m_top.walk() if e.kind != "template"] == before
    assert (previewpick.STEP, previewpick.BIG_STEP) == (1.0, 10.0)


def test_tab_selects_the_element_beside_the_selected_one_round_the_ends(window):
    _opened(window)
    beside = [child for child in window.m_top.children if child.guid]
    assert len(beside) >= 2
    view = window.preview
    assert view.focusNextPrevChild(True) and window.m_selected.node is beside[0].node  # none selected: the first
    view.focusNextPrevChild(True)
    assert window.m_selected.node is beside[1].node
    for _step in range(len(beside) - 1):
        view.focusNextPrevChild(True)
    assert window.m_selected.node is beside[0].node  # round the end
    view.focusNextPrevChild(False)
    assert window.m_selected.node is beside[-1].node
    window._pick(None)
    editkeys.step_sibling(window, -1)
    assert window.m_selected.node is beside[-1].node  # backwards from nothing: the last


def test_an_element_is_copied_and_pasted_with_a_new_guid_beside_its_original(window):
    _opened(window)
    original = title_element(window)
    count, position = len(_names(window)), fields.get(original.node, "Position")
    editkeys.paste(window)
    assert len(_names(window)) == count and window.statusBar().currentMessage()  # nothing copied yet: said
    window._pick(original)
    assert editkeys.copy(window) and window.m_clip.name == "Title"
    editkeys.paste(window)
    settle_window(window)
    pasted = window.m_selected
    assert _names(window).count("Title") == 1 and pasted.name == "Title_2"  # a name of its own (the link finds by name)
    assert pasted.guid != original.guid  # the copy is selected
    assert pasted.parent.node is title_element(window).parent.node
    assert fields.get(pasted.node, "Position") == (position[0] + 10.0, position[1] + 10.0, position[2])
    assert fields.get(pasted.node, "Text") == fields.get(original.node, "Text")
    editkeys.paste(window)  # again: a third, with a GUID of its own
    settle_window(window)
    titles = [element for element in elements.tree(window.doc.m_root).walk() if element.name.startswith("Title")]
    assert len({e.guid for e in titles}) == len({e.name for e in titles}) == 3  # distinct GUIDs and names
    window.undo()
    window.undo()
    settle_window(window)
    assert _names(window).count("Title") == 1 and "Title_2" not in _names(window)
    window._pick(None)
    assert not editkeys.copy(window)  # nothing selected: said, the held element stays
    assert window.m_clip.name == "Title"


def test_cut_removes_the_element_and_paste_brings_it_into_another_file(window):
    _opened(window)
    window._pick(title_element(window))
    editkeys.cut(window)
    settle_window(window)
    assert "Title" not in _names(window)
    _opened(window, INNER)
    count = len(_names(window))
    editkeys.paste(window)
    settle_window(window)
    assert len(_names(window)) == count + 1 and "Title" in _names(window) and window.doc.m_key == INNER
    assert window.doc.to_bytes()  # the pasted object's types are known to this file: it encodes


def test_a_pasted_group_brings_a_template_of_its_own_into_the_other_file(window):
    _opened(window)
    window._edit(lambda doc: add_group(doc))
    settle_window(window)
    box = next(e for e in elements.tree(window.doc.m_root).walk() if e.name == "Box")
    window._pick(box)
    assert editkeys.copy(window) and set(window.m_clip.groups) == set(elements.groups_of(window.doc.m_root))
    _opened(window, INNER)
    editkeys.paste(window)
    settle_window(window)
    root = window.doc.m_root
    pasted = next(e for e in elements.tree(root).walk() if e.name == "Box")
    assert [child.name for child in pasted.children] == ["InGroup"]  # not an empty group
    assert list(elements.groups_of(root)) == [pasted.template]
    assert window.doc.to_bytes()  # the template's types are known to this file: it encodes
    editkeys.paste(window)  # again: a template of its own each time
    settle_window(window)
    assert len(elements.groups_of(root)) == 2 and window.m_selected.name == "Box_2"


def test_the_element_keys_act_only_in_the_canvas_and_the_outline(window):
    edit = {
        action.shortcut().toString(): action for group in accesskeys.menu_groups(window.menuBar()) for action in group
    }
    for keys in ("Ctrl+C", "Ctrl+X", "Ctrl+V", "Ctrl+D", "Del"):
        action = edit[keys]
        assert action.shortcutContext() == Qt.ShortcutContext.WidgetWithChildrenShortcut
        assert {window.preview, window.element_tree} <= set(action.associatedObjects())
    assert edit["Ctrl+Shift+S"].text().replace("&", "") == "Save all into the project"
    assert edit["Ctrl+P"].shortcutContext() == Qt.ShortcutContext.WindowShortcut
    assert "Save preview picture" not in edit["Ctrl+Shift+S"].text()  # the picture lost the key to Save all


def test_space_held_makes_a_drag_pan_and_selects_nothing(window):
    _opened(window)
    view = window.preview
    _key(view, Qt.Key.Key_Space)
    before, selection = QPointF(view.m_offset), window.m_selection
    for kind, at in ((QEvent.Type.MouseButtonPress, QPointF(300, 300)), (QEvent.Type.MouseMove, QPointF(320, 290)),
                     (QEvent.Type.MouseButtonRelease, QPointF(320, 290))):  # fmt: skip
        held = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else Qt.MouseButton.LeftButton
        QApplication.sendEvent(view, QMouseEvent(kind, at, QPointF(view.mapToGlobal(at.toPoint())),
                                                 Qt.MouseButton.LeftButton, held, Qt.KeyboardModifier.NoModifier))  # fmt: skip
    assert view.m_offset - before == QPointF(20, -10) and window.m_selection == selection
    _key(view, Qt.Key.Key_Space, kind=QEvent.Type.KeyRelease)
    assert not view._m_is_space_held


def test_ctrl_p_goes_to_a_file_by_its_name(window, monkeypatch):
    shown = []

    def choose(dialog) -> int:
        dialog.m_search.setText(INNER)  # its GUID finds it, as its name would
        shown.append([dialog.m_list.item(row).text() for row in range(dialog.m_list.count())])
        dialog.accept()
        return int(QDialog.DialogCode.Accepted)

    monkeypatch.setattr(widgets.CListPicker, "exec", choose)
    editkeys.go_to_file(window)
    settle_window(window)
    assert window.doc.m_key == INNER and len(shown[0]) == 1
    monkeypatch.setattr(widgets.CListPicker, "exec", lambda dialog: int(QDialog.DialogCode.Rejected))
    editkeys.go_to_file(window)  # cancelled: the file stays
    assert window.doc.m_key == INNER


def test_save_all_keeps_every_file_with_edits(window):
    for key in (SCENE, OUTER):
        _opened(window, key)
        element = next(child for child in window.m_top.children if child.guid)
        window._edit(lambda doc, node=element.node: doc.rename(node, "Renamed"))
        settle_window(window)
    assert sum(doc.dirty for doc in window.m_docs.values()) == 2
    assert editkeys.save_all(window)
    assert not any(doc.dirty for doc in window.m_docs.values())
    assert all(doc.m_origin == "project" for doc in window.m_docs.values())
    assert "2" in window.statusBar().currentMessage()
    assert editkeys.save_all(window)  # nothing left to keep: nothing said anew, still true
