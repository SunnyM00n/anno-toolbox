"""The preview widget (``uiedit.preview`` with its picker, ``previewpick``): the outlines of lists the game never
filled, drawn and picked in the design view, and the pointer's gestures: hover, click, cycle, enter, leave, drag."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from tests.uiedit.uieditfakes import image_node, root_node, template_container

from annotoolbox.infra.i18n import tr
from annotoolbox.uicore.drawlist import SGhost
from annotoolbox.uicore.framepick import SSelection
from annotoolbox.uiedit import phoenixsource, preview, previewpick
from annotoolbox.uiengine import designpick, elements, layout
from annotoolbox.uiengine.layout import SBox, SFrame
from annotoolbox.uiengine.playstate import SHit

UNIT = (1.0, 0.0, 0.0, 1.0, 100.0, 100.0)
INNER_FILE = "22222222-2222-3333-4444-555555555555"


def _show(frame: SFrame, top: elements.SElement) -> preview.CPreview:
    """A preview at zoom 1 without an offset on ``frame``: a widget point is a point of the reference space."""
    QApplication.instance() or QApplication([])
    widget = preview.CPreview(phoenixsource.registered())
    widget.resize(500, 400)
    widget.m_is_fit = False
    widget.m_zoom, widget.m_offset = 1.0, QPointF(0, 0)
    widget.show_frame(frame, None)
    widget.m_pick.set_areas(designpick.areas(frame, top))
    return widget


def _top() -> elements.SElement:
    return elements.SElement(root_node("11111111-2222-3333-4444-555555555555"), "template")


def _child(top: elements.SElement, node: dict, kind: str) -> elements.SElement:
    element = elements.SElement(node, kind, top)
    top.children.append(element)
    return element


def _widget(is_playing: bool) -> tuple[preview.CPreview, elements.SElement]:
    """A list the game did not fill: its element's own box has no size, its template is outlined."""
    top = _top()
    rows = _child(top, image_node("Rows"), "image")
    frame = SFrame((400.0, 300.0))
    frame.boxes[id(rows.node)] = SBox(UNIT, (0.0, 0.0))  # pattern: ok (the frame keys its boxes so)
    frame.ghosts.append(SGhost(UNIT, (200.0, 100.0), UNIT, (80.0, 40.0), id(rows.node), "Rows"))
    widget = _show(frame, top)
    if is_playing:
        widget.m_play = SimpleNamespace(m_active=True, paint=lambda painter: None)
    return widget, rows


def _has_ghost_color(widget: preview.CPreview) -> bool:
    """Whether the template's top edge (y 100) is no longer the checker: the outline, antialiased over two rows."""
    image = widget.grab().toImage()
    checker = QColor(*preview.CHECKER).getRgb()[:3]
    return any(image.pixelColor(x, y).getRgb()[:3] != checker for x in range(105, 175) for y in (99, 100))


def test_an_empty_lists_template_is_outlined_and_selects_the_element_that_places_it():
    widget, rows = _widget(is_playing=False)
    assert widget.m_pick.stack(QPointF(120, 120)) == [designpick.own_path(rows)]  # the element's own box has no size
    assert widget.m_pick.stack(QPointF(250, 160)) == []  # only the template takes the click, not the whole list
    assert _has_ghost_color(widget)


def test_play_mode_shows_no_outline_and_takes_no_click_on_it():
    widget, _rows = _widget(is_playing=True)
    assert widget.ghosts() == [] and widget.m_pick.stack(QPointF(120, 120)) == []
    assert not _has_ghost_color(widget)


def test_an_outline_says_why_nothing_is_there():
    widget, _rows = _widget(is_playing=False)
    empty = SGhost(UNIT, (200.0, 100.0), UNIT, (80.0, 40.0), 7, "Rows")
    pages = SGhost(UNIT, (80.0, 40.0), UNIT, (80.0, 40.0), 7, "Pages", is_set_at_run_time=True)
    assert widget.ghost_text(empty) != widget.ghost_text(pages)
    assert widget.ghost_text(pages) == tr("ui.set_at_run_time")


class Scene:
    """A panel that places a file with two buttons, one over part of the other, and a picture beside it."""

    def __init__(self) -> None:
        top = _top()
        self.panel = _child(top, template_container("Panel", INNER_FILE), "container")
        self.picture = _child(top, image_node("Beside"), "image")
        back, front = (elements.SElement(image_node(name), "image") for name in ("Back", "Front"))
        frame = SFrame((400.0, 300.0))
        frame.boxes[id(self.panel.node)] = SBox(
            (1.0, 0.0, 0.0, 1.0, 20.0, 20.0), (200.0, 200.0)
        )  # pattern: ok (the frame's keys)
        frame.boxes[id(self.picture.node)] = SBox(
            (1.0, 0.0, 0.0, 1.0, 300.0, 20.0), (60.0, 60.0)
        )  # pattern: ok (the frame's keys)
        self.p_panel, self.p_picture = designpick.own_path(self.panel), designpick.own_path(self.picture)
        self.p_back, self.p_front = ((*self.p_panel, (element.guid, None)) for element in (back, front))
        frame.hits.append(SHit((1.0, 0.0, 0.0, 1.0, 40.0, 40.0), (120.0, 120.0), self.p_back, None, back, {}))
        frame.hits.append(SHit((1.0, 0.0, 0.0, 1.0, 60.0, 60.0), (60.0, 60.0), self.p_front, None, front, {}))
        self.widget = _show(frame, top)
        self.chosen: list[SSelection] = []
        self.widget.selected.connect(self.chosen.append)
        self.widget.selected.connect(self.widget.select)  # as the window does: the choice becomes the selection

    def click(self, x: int, y: int, modifier=Qt.KeyboardModifier.NoModifier) -> SSelection:
        QTest.mouseClick(self.widget, Qt.MouseButton.LeftButton, modifier, QPoint(x, y))
        return self.widget.m_pick.m_selection


def test_a_click_selects_the_top_level_and_ctrl_the_deepest_element():
    scene = Scene()
    assert scene.click(80, 80) == SSelection((), scene.p_panel)  # on a button: the panel that places it
    assert scene.click(80, 80, Qt.KeyboardModifier.ControlModifier) == SSelection(scene.p_panel, scene.p_front)
    assert scene.click(320, 40) == SSelection((), scene.p_picture)  # outside the entered file: back at the top
    assert scene.click(390, 290) == SSelection()  # on nothing
    assert scene.chosen[-1] == SSelection()


def test_a_double_click_enters_and_escape_leaves():
    scene = Scene()
    QTest.mouseDClick(scene.widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(80, 80))
    assert scene.widget.m_pick.m_selection == SSelection(scene.p_panel, scene.p_front)  # entered, the button picked
    QTest.keyClick(scene.widget, Qt.Key.Key_Escape)
    assert scene.widget.m_pick.m_selection == SSelection((), scene.p_panel)  # up one level
    QTest.keyClick(scene.widget, Qt.Key.Key_Return)
    assert scene.widget.m_pick.m_selection == SSelection(scene.p_panel, None)  # Enter enters the container
    QTest.keyClick(scene.widget, Qt.Key.Key_Escape)
    QTest.keyClick(scene.widget, Qt.Key.Key_Escape)
    assert scene.widget.m_pick.m_selection == SSelection()  # at the top: no selection


def test_a_second_click_on_one_spot_and_alt_take_the_element_below():
    scene = Scene()
    scene.widget.select(SSelection(scene.p_panel, None))  # the panel's file entered
    assert scene.click(80, 80).path == scene.p_front
    assert scene.click(80, 80).path == scene.p_back  # the same spot again: what lies below
    assert scene.click(80, 80).path == scene.p_front  # round to the top
    assert scene.click(81, 80, Qt.KeyboardModifier.AltModifier).path == scene.p_back  # Alt and a click
    assert scene.widget.m_offset == QPointF(0, 0)  # which panned nothing


def _move(widget: preview.CPreview, x: float, y: float) -> None:
    """The pointer moved over the widget with no button down (sent directly: the widget is not on a screen)."""
    at = QPointF(x, y)
    event = QMouseEvent(QEvent.Type.MouseMove, at, at, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier)  # fmt: skip
    QApplication.sendEvent(widget, event)


def test_hover_outlines_what_a_click_would_select_and_never_lays_out(monkeypatch):
    scene = Scene()
    monkeypatch.setattr(layout, "place", lambda *_args, **_more: (_ for _ in ()).throw(AssertionError("laid out")))
    _move(scene.widget, 80, 80)
    assert scene.widget.m_pick.m_hover == scene.p_panel
    hovered = scene.widget.grab().toImage().pixelColor(20, 120).getRgb()[:3]  # the panel's left edge
    _move(scene.widget, 390, 290)
    assert scene.widget.m_pick.m_hover is None
    plain = scene.widget.grab().toImage().pixelColor(20, 120).getRgb()[:3]
    red, green, blue = previewpick.HOVER
    assert hovered != plain and hovered[2] > hovered[0] and blue > red  # the hover colour, antialiased over two columns
    scene.widget.select(SSelection(scene.p_panel, None))
    _move(scene.widget, 80, 80)
    assert scene.widget.m_pick.m_hover == scene.p_front and scene.widget.m_pick.m_hit_ms < 16.0
    assert not scene.chosen  # hovering selects nothing


def test_the_select_menu_lists_everything_under_the_pointer_top_first():
    scene = Scene()
    entries = scene.widget.m_pick.menu_entries(QPointF(80, 80))
    assert [text.strip() for text, _selection in entries] == ["Front (image)", "Back (image)", "Panel (container)"]
    assert entries[0][1] == SSelection(scene.p_panel, scene.p_front) and entries[2][1] == SSelection((), scene.p_panel)
    assert entries[0][0].startswith("    ") and not entries[2][0].startswith(" ")  # indented by depth
    assert scene.widget.m_pick.menu_entries(QPointF(390, 290)) == []


def test_a_drag_moves_an_element_of_the_open_file_and_not_one_of_a_placed_file():
    scene = Scene()
    moved: list[tuple] = []
    scene.widget.moved.connect(lambda path, dx, dy: moved.append((path, dx, dy)))
    QTest.mousePress(scene.widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(320, 40))
    QTest.mouseMove(scene.widget, QPoint(330, 45))
    QTest.mouseRelease(scene.widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(330, 45))
    assert moved == [(scene.p_picture, 10.0, 5.0)]
    scene.widget.select(SSelection(scene.p_panel, None))
    QTest.mousePress(scene.widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(80, 80))
    QTest.mouseMove(scene.widget, QPoint(95, 95))
    QTest.mouseRelease(scene.widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(95, 95))
    assert len(moved) == 1 and scene.widget.m_pick.m_selection.path == scene.p_front  # selected, not dragged
