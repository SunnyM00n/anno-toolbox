"""A label's text edited in place in the UI editor's window, offscreen (``uiedit.textinplace`` with its overlay): a
label inside a placed widget file is clicked and its editor opened; a line goes into the project's text edits as one
undo step, a stored text into its file, a bound text nowhere; one layout per commit."""

from __future__ import annotations

import uuid

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QFocusEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, IMAGE, image_file, scene_instance, template_container, ui_file_bytes
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS

from annotoolbox.formats import phoenixedit
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.gamedata.texts.editfile import CEditFile
from annotoolbox.sources import gametree
from annotoolbox.suite import textlines
from annotoolbox.suite.link import links
from annotoolbox.textedit import linelink, projectpart
from annotoolbox.uicore.framepick import SSelection
from annotoolbox.uiedit import textoverlay
from annotoolbox.uiengine import layout

SCENE, GAME = "textscene", "anno117"
INFO = str(uuid.uuid5(uuid.NAMESPACE_URL, "textinplace-info"))
LOCA = "A010 D068 1398 4305"
LINE = int("A010D06813984305", 16) - (1 << 64)


def _label(name: str, y: float, text: str = "", loca: str = "") -> dict:
    node = scene_instance("41a404e5", name, (0.0, y, 0.0))
    phoenixedit.set_field(node, "TextPlane", (300.0, 40.0))
    if text:
        phoenixedit.set_field(node, "Text", text)
    if loca:
        phoenixedit.set_field(node, "LocalizationId", loca)
    return node


def info_file() -> bytes:
    """A widget file of three plain labels: one names a line, one stores its text, one is written by a binding."""
    root = phoenixedit.new_object(
        SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=uuid.UUID(INFO).bytes_le, is_root=True, versions=VERSIONS
    )
    bound = _label("Bound", 200.0)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    for node in (_label("Headline", 0.0, loca=LOCA), _label("Note", 100.0, "Stored words"), bound):
        wf.add_instance(node)
    wf.add_property("Title", "string", "Hello")
    wf.bind(wf.own("Title"), wf.end(bound, [phoenixedit.BUILTIN["Text"]]))
    wf.finish("textinplace-info")
    return ui_file_bytes("WI", root)


def scene_file() -> bytes:
    root = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(root, "ReferenceSize", (1920.0, 1080.0))
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(template_container("Panel", INFO, (100.0, 100.0, 0.0)))
    own = _label("Own", 600.0, "Own words")
    wf.add_instance(own)
    wf.finish("textinplace-scene")
    return ui_file_bytes("SC", root)


@pytest.fixture
def answered(monkeypatch):
    """The project's text lines answered as the Toolbox's window does while the Texts page is not made; whatever
    answered before the test answers again after it."""
    handlers = {
        links.TEXT_LINES: lambda *arguments: linelink.lines(None, *arguments),
        links.WRITE_TEXT_LINE: lambda *arguments: linelink.write(None, *arguments),
    }
    monkeypatch.setattr(links, "_g_providers", handlers)


@pytest.fixture
def window(qt, tmp_path):
    """The UI editor on a scene that places the widget file of labels, laid out on this thread."""
    from annotoolbox.suite.settings import CSettings
    from annotoolbox.uiedit.uiwindow import CUiWindow, _CGame

    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    for key, data in ((INFO, info_file()), (SCENE, scene_file()), (IMAGE, image_file())):
        (gen / key).write_bytes(data)
    texts = tmp_path / "game" / "data/base/config/gui/texts_english.xml"
    texts.parent.mkdir(parents=True)
    texts.write_text(
        f"<TextExport><Texts><Text><LineId>{LINE}</LineId><Text>Tom &amp; Jerry</Text></Text></Texts></TextExport>",
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    opened = CUiWindow(CSettings(workspace=str(tmp_path / "ws"), project=str(tmp_path / "proj")))
    opened.m_is_layout_synchronous = True
    opened.resize(1200, 800)
    opened._opened(GAME, "", _CGame(GAME, gametree.loose_tree(tmp_path / "game"), None))
    opened.open_file(SCENE)
    view = opened.preview
    view.m_is_fit, view.m_zoom, view.m_offset = False, 0.5, QPointF(0, 0)
    yield opened
    for doc in opened.m_docs.values():
        doc.m_undo.mark_clean()
    opened.close()
    textlines.reset()
    qt.processEvents()


def _path(window, *names: str):
    for area in window.preview.m_pick.m_areas.order:
        if _names(window, area.path) == names:
            return area.path
    raise KeyError(names)


def _names(window, path) -> tuple[str, ...]:
    from annotoolbox.uiengine import designpick

    files = window.game.m_files
    found = [SSelection(path[:depth], path[: depth + 1]) for depth in range(len(path))]
    return tuple(designpick.resolve(files, window.doc.m_key, window.m_top, selection)[2].name for selection in found)


def _point(window, path) -> QPoint:
    area = window.preview.m_pick.m_areas.by_path[path]
    x, y = layout.apply(area.matrix, area.size[0] / 2, area.size[1] / 2)
    view = window.preview
    return QPoint(round(view.m_offset.x() + x * view.m_zoom), round(view.m_offset.y() + y * view.m_zoom))


def _shown(window) -> list[str]:
    return [item.text for item in window.m_frame.items if item.kind == "text"]


def _type(window, text: str, key=Qt.Key.Key_Return, modifier=Qt.KeyboardModifier.NoModifier) -> None:
    """Replace the open editor's text and end the edit with a key."""
    editor = window.preview.m_text_overlay
    assert isinstance(editor, textoverlay.CTextEditor) and editor.isVisibleTo(window.preview)
    editor.m_box.setPlainText(text)
    QTest.keyClick(editor.m_box, key, modifier)


def _layouts(window, monkeypatch) -> list:
    """Count the layouts from now on."""
    from annotoolbox.uiedit import uiframe

    counted, place = [], layout.place

    def counting(*arguments, **more):
        counted.append(arguments[0])
        return place(*arguments, **more)

    monkeypatch.setattr(uiframe.layout, "place", counting)
    return counted


def test_a_label_inside_a_placed_file_is_picked_from_the_scene_and_edited_with_one_gesture(window, answered):
    """Ctrl and a double click on a text seen in the scene: the label is selected, its file entered, its editor
    open over its box with the line as written and the chip that says what the edit writes."""
    headline = _path(window, "Panel", "Headline")
    at = _point(window, headline)
    QTest.mouseClick(window.preview, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier, at)
    assert window.m_selection == SSelection(headline[:-1], headline) and window.m_selected.kind == "label"
    QTest.mouseDClick(window.preview, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier, at)
    editor = window.preview.m_text_overlay
    assert isinstance(editor, textoverlay.CTextEditor) and editor.text() == "Tom & Jerry"
    assert str(LINE) in editor.m_chip.text() and "English" in editor.m_chip.text()
    assert editor.geometry().contains(at)  # over the label's box
    QTest.keyClick(editor.m_box, Qt.Key.Key_Escape)
    assert editor.m_is_done and _shown(window)[0] == "Tom & Jerry"  # cancelled: nothing written
    assert not projectpart.edits_path(window.project(), GAME).exists()


def test_a_line_is_written_into_the_projects_text_edits_as_one_undo_step_with_one_layout(window, answered, monkeypatch):
    headline = _path(window, "Panel", "Headline")
    window.preview.selected.emit(SSelection(headline[:-1], headline))
    counted = _layouts(window, monkeypatch)
    QTest.keyClick(window.preview, Qt.Key.Key_F2)
    _type(window, "Tom and {Jerry}")
    path = projectpart.edits_path(window.project(), GAME)
    assert CEditFile.load(path, GAME).get("english", str(LINE)).text == "Tom and {Jerry}"  # as written
    assert len(counted) == 1 and any(text.startswith("Tom and ") for text in _shown(window))  # one layout shows it
    assert not window.doc.dirty and not window.m_docs[next(k for k in window.m_docs if k != SCENE)].dirty
    assert " * - " not in window.windowTitle()  # no file of the mod changed
    assert window.m_selected is not None and window.m_selected.name == "Headline"  # still selected
    window.undo()
    assert CEditFile.load(path, GAME).get("english", str(LINE)) is None and "Tom & Jerry" in _shown(window)
    window.redo()
    assert CEditFile.load(path, GAME).get("english", str(LINE)).text == "Tom and {Jerry}"
    assert len(counted) == 3  # one layout for the undo and one for the redo
    QTest.keyClick(window.preview, Qt.Key.Key_Return)  # Enter on the selected label opens the editor too
    _type(window, "Tom & Jerry")  # the game's own words again: no line of the project stands over it
    assert CEditFile.load(path, GAME).get("english", str(LINE)) is None


def test_a_stored_text_is_written_into_the_file_that_owns_the_label(window, answered):
    note = _path(window, "Panel", "Note")
    window.preview.selected.emit(SSelection(note[:-1], note))
    QTest.keyClick(window.preview, Qt.Key.Key_F2)
    editor = window.preview.m_text_overlay
    assert editor.text() == "Stored words" and not editor.m_chip.text()  # the file's own text: no chip
    _type(window, "New words")
    placed = next(doc for key, doc in window.m_docs.items() if key != SCENE)
    assert placed.dirty and not window.doc.dirty and "New words" in _shown(window)
    assert fields.get(window.m_selected.node, "Text") == "New words"
    assert not projectpart.edits_path(window.project(), GAME).exists()  # no text line of the project
    window.undo()
    assert "Stored words" in _shown(window) and not placed.dirty
    own = _path(window, "Own")
    window.preview.selected.emit(SSelection((), own))  # a label of the scene itself
    QTest.mouseDClick(window.preview, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, _point(window, own))
    _type(window, "Scene words")
    assert window.doc.dirty and "Scene words" in _shown(window)


def test_a_click_outside_keeps_what_was_typed_and_an_unchanged_text_writes_nothing(window, answered, monkeypatch):
    note = _path(window, "Panel", "Note")
    window.preview.selected.emit(SSelection(note[:-1], note))
    counted = _layouts(window, monkeypatch)
    QTest.keyClick(window.preview, Qt.Key.Key_F2)
    window.preview.m_text_overlay.m_box.setPlainText("Typed")
    left = QFocusEvent(QEvent.Type.FocusOut)  # the click outside: the focus leaves the editor (no screen: sent)
    QApplication.sendEvent(window.preview.m_text_overlay.m_box, left)
    assert "Typed" in _shown(window) and len(counted) == 1
    QTest.keyClick(window.preview, Qt.Key.Key_F2)
    QTest.keyClick(window.preview.m_text_overlay.m_box, Qt.Key.Key_Return)  # nothing typed
    assert len(counted) == 1 and len(next(d for k, d in window.m_docs.items() if k != SCENE).m_undo.m_commands) == 1


def test_a_text_a_binding_writes_is_not_edited_and_says_where_to_go(window, answered):
    bound = _path(window, "Panel", "Bound")
    window.preview.selected.emit(SSelection(bound[:-1], bound))
    QTest.keyClick(window.preview, Qt.Key.Key_F2)
    note = window.preview.m_text_overlay
    assert isinstance(note, textoverlay.CBoundNote) and note.isVisibleTo(window.preview)
    from PySide6.QtWidgets import QPushButton

    buttons = note.findChildren(QPushButton)
    assert len(buttons) == 2
    window.docks["Bindings"].hide()
    buttons[1].click()  # Show the binding
    assert not window.docks["Bindings"].isHidden()
    assert not any(doc.dirty for doc in window.m_docs.values())


def test_a_line_another_app_writes_shows_in_the_preview_after_one_layout(window, answered, monkeypatch):
    counted = _layouts(window, monkeypatch)
    textlines.write(window.project(), GAME, "english", str(LINE), "Written elsewhere")
    assert "Written elsewhere" in _shown(window) and len(counted) == 1
    textlines.write(window.project(), GAME, "german", str(LINE), "Anderswo")  # another language: not what is shown
    assert "Written elsewhere" in _shown(window)
    textlines.write(window.project(), "anno1800", "english", str(LINE), "Another game")
    assert "Written elsewhere" in _shown(window) and len(counted) == 2  # the other game's line is none of this window's


def test_the_projects_lines_show_when_the_game_opens(qt, tmp_path, answered, window):
    from annotoolbox.uiedit.uiwindow import _CGame

    textlines.write(window.project(), GAME, "english", str(LINE), "Kept in the project")
    window._opened(GAME, "", _CGame(GAME, window.game.m_tree, None))  # the game opened again: the file is read
    window.open_file(SCENE)
    assert "Kept in the project" in _shown(window)


def test_without_the_texts_app_a_line_is_not_edited_and_the_reason_is_said(window, monkeypatch):
    monkeypatch.setattr(links, "_g_providers", {})  # the editor alone in a window of its own
    headline = _path(window, "Panel", "Headline")
    window.preview.selected.emit(SSelection(headline[:-1], headline))
    window.preview.m_text_overlay = None
    QTest.keyClick(window.preview, Qt.Key.Key_F2)
    assert window.preview.m_text_overlay is None and str(LINE) in window.statusBar().currentMessage()


def test_a_wrapping_editor_breaks_the_line_on_enter_and_commits_on_ctrl_enter(qt):
    from PySide6.QtWidgets import QWidget

    parent = QWidget()
    parent.resize(400, 300)
    got: list[str] = []
    editor = textoverlay.CTextEditor(parent, "one", "", is_wrapping=True)
    editor.committed.connect(got.append)
    textoverlay.place(editor, parent.rect().adjusted(350, 280, 0, 0), parent.rect())
    assert parent.rect().contains(editor.geometry()) and editor.width() >= textoverlay.MIN_WIDTH_PX  # kept inside
    editor.start()
    QTest.keyClick(editor.m_box, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClick(editor.m_box, Qt.Key.Key_Return)
    QTest.keyClicks(editor.m_box, "two")
    assert got == [] and editor.text() == "one\ntwo"
    QTest.keyClick(editor.m_box, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    assert got == ["one\ntwo"]
    editor.commit()
    assert got == ["one\ntwo"]  # once
