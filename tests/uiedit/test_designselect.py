"""The UI editor's selection across files (``uiedit.designselect``) in the window, offscreen: the Outline, the
Inspector and the bindings follow a pick without a new layout or a rebuilt tree, a placed widget file is entered and
left by its breadcrumb, and an edit inside it goes to that file's document."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.uiedit.uieditfakes import GEN, OUTER, open_scene, settle_window

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uicore.framepick import SSelection
from annotoolbox.uiedit import designselect
from annotoolbox.uiengine import elements, layout

SCENE = "composed"


@pytest.fixture
def opened(window):
    """The window with the composed scene laid out and the files' users read."""
    open_scene(window, SCENE)
    settle_window(window)
    window.m_background.join()  # the scan of who places which file
    window.qt.processEvents()
    return window


def _settle(window) -> None:
    """Let an entered file be decoded off the window's thread and taken, then the layouts run."""
    window.m_background.join()
    window.qt.processEvents()
    settle_window(window)


def _path(window, *names: str):
    """The path of the area whose steps have these names, from the frame's areas."""
    for area in window.preview.m_pick.m_areas.order:
        found = [SSelection(area.path[:depth], area.path[: depth + 1]) for depth in range(len(area.path))]
        if tuple(_element(window, selection).name for selection in found) == names:
            return area.path
    raise KeyError(names)


def _element(window, selection: SSelection) -> elements.SElement:
    from annotoolbox.uiengine import designpick

    return designpick.resolve(window.game.m_files, window.doc.m_key, window.m_top, selection)[2]


def _crumbs(window) -> list[str]:
    from PySide6.QtWidgets import QToolButton

    row = window.crumb_bar.layout()
    widgets = [row.itemAt(i).widget() for i in range(row.count())]
    return [widget.text() for widget in widgets if isinstance(widget, QToolButton)]


def test_a_pick_in_the_preview_is_followed_without_a_new_layout_or_a_rebuilt_outline(opened, monkeypatch):
    window = opened
    frame, root_row = window.m_frame, window.element_tree.topLevelItem(0)
    monkeypatch.setattr(layout, "place", lambda *_args, **_more: (_ for _ in ()).throw(AssertionError("laid out")))
    outer = _path(window, "Outer")
    window.preview.selected.emit(SSelection((), outer))
    assert window.m_selected.name == "Outer" and window.m_frame is frame and not window._m_is_placing
    assert window.element_tree.topLevelItem(0) is root_row  # the same rows: selected, not built again
    assert window.element_tree.currentItem().text(0) == "Outer"
    assert window.preview.m_pick.m_selection == SSelection((), outer) and window.owner_note.isHidden()
    assert window.props.topLevelItemCount() > 0  # the Inspector shows it
    assert _crumbs(window) == [SCENE]
    window.preview.selected.emit(SSelection())
    assert window.m_selected is None and window.element_tree.currentItem() is None


def test_entering_a_widget_file_grows_the_breadcrumb_and_says_whose_file_it_is(opened):
    window = opened
    outer, first = _path(window, "Outer"), _path(window, "Outer", "First")
    frame = window.m_frame
    window.preview.selected.emit(SSelection(outer, None))  # the double click on the container
    _settle(window)
    assert _crumbs(window) == [SCENE, "Outer"] and window.m_frame is frame  # entered without a layout
    assert designselect.edited_doc(window) is window.m_docs[OUTER] and window.doc.m_key == SCENE
    assert not window.owner_note.isHidden() and "1 place" in window.owner_note.text()  # the users index
    assert window.m_selected is None and window.preview.m_pick.m_selection.level == outer
    rows = window.m_outline[(outer[0][0], first[1][0])]  # the placed file's rows, listed under its container
    assert rows.text(0) == "First" and rows.parent().text(0) == "Outer"
    window.preview.selected.emit(SSelection(outer, first))  # a click inside
    assert window.m_selected.name == "First" and window.element_tree.currentItem() is rows
    assert "1" in window.docks["Bindings"].windowTitle()  # the entered file's bindings, those naming the element
    window.crumb_bar.layout().itemAt(0).widget().click()  # the breadcrumb's first step: back to the scene
    assert window.preview.m_pick.m_selection == SSelection() and window.owner_note.isHidden()
    assert _crumbs(window) == [SCENE]


def test_escape_leaves_one_level_and_the_outline_enters_as_needed(opened):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    window = opened
    outer, first = _path(window, "Outer"), _path(window, "Outer", "First")
    window.preview.selected.emit(SSelection(outer, first))  # Ctrl and a click: the deepest element, its file entered
    _settle(window)
    assert window.m_selected.name == "First" and _crumbs(window) == [SCENE, "Outer"]
    QTest.keyClick(window.preview, Qt.Key.Key_Escape)
    assert window.m_selection == SSelection((), outer) and window.m_selected.name == "Outer"
    QTest.keyClick(window.preview, Qt.Key.Key_Escape)
    assert window.m_selection == SSelection() and window.m_selected is None
    window.element_tree.setCurrentItem(window.m_outline[(outer[0][0], first[1][0])])  # a click on the greyed row
    assert window.m_selection == SSelection(outer, first) and window.m_selected.name == "First"


def test_an_edit_inside_an_entered_file_goes_to_its_document_and_is_kept_with_it(opened):
    window = opened
    outer, first = _path(window, "Outer"), _path(window, "Outer", "First")
    window.preview.selected.emit(SSelection(outer, first))
    _settle(window)
    was = layout.apply(window.preview.m_pick.m_areas.by_path[first].matrix, 0.0, 0.0)
    node = window.m_selected.node
    window.props.edit_field.emit(node, "Position", (130.0, 0.0, 0.0))  # the Inspector's edit: 30 further right
    _settle(window)
    placed, scene = window.m_docs[OUTER], window.doc
    assert placed.dirty and not scene.dirty and fields.get(node, "Position") == (130.0, 0.0, 0.0)
    now = layout.apply(window.preview.m_pick.m_areas.by_path[first].matrix, 0.0, 0.0)
    assert now[0] == pytest.approx(was[0] + 30.0)  # the scene's preview shows the placed file's edit
    assert window.m_selection == SSelection(outer, first) and window.m_selected.name == "First"  # still selected
    assert _crumbs(window) == [SCENE, "Outer *"] and " * - " in window.windowTitle()  # the unsaved mark
    window.undo()
    _settle(window)
    assert not placed.dirty and _crumbs(window) == [SCENE, "Outer"]  # undo is the edited file's
    window.redo()
    _settle(window)
    assert window.save() and not placed.dirty
    kept = Path(window.settings.project) / "ui-edits" / "anno117" / GEN / OUTER
    assert kept.read_bytes() == placed.to_bytes() and _crumbs(window) == [SCENE, "Outer"]
    assert " * - " not in window.windowTitle()


def test_removing_the_entered_container_leaves_its_file(opened):
    window = opened
    outer, first = _path(window, "Outer"), _path(window, "Outer", "First")
    window.preview.selected.emit(SSelection(outer, first))
    _settle(window)
    container = elements.by_guid(window.m_top, outer[0][0])
    window._edit_open(lambda doc: doc.remove(container))
    _settle(window)
    assert window.m_selection == SSelection() and window.m_selected is None and _crumbs(window) == [f"{SCENE} *"]
    assert designselect.edited_doc(window) is window.doc
