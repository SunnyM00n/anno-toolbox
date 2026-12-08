"""The preview widget's outlines of lists the game never filled (``uiedit.preview``): drawn and picked in the design
view, a tooltip, nothing in Play mode."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from annotoolbox.infra.i18n import tr
from annotoolbox.uicore.drawlist import SGhost
from annotoolbox.uiedit import preview
from annotoolbox.uiengine.layout import SBox, SFrame

UNIT = (1.0, 0.0, 0.0, 1.0, 100.0, 100.0)


def _widget(is_playing: bool) -> preview.CPreview:
    QApplication.instance() or QApplication([])
    frame = SFrame((400.0, 300.0), boxes={7: SBox((1.0, 0.0, 0.0, 1.0, 100.0, 100.0), (0.0, 0.0))})
    frame.ghosts.append(SGhost(UNIT, (200.0, 100.0), UNIT, (80.0, 40.0), 7, "Rows"))
    widget = preview.CPreview()
    widget.resize(500, 400)
    widget.m_is_fit = False
    widget.m_zoom, widget.m_offset = 1.0, QPointF(0, 0)
    widget.show_frame(frame, None)
    if is_playing:
        widget.m_play = SimpleNamespace(m_active=True, paint=lambda painter: None)
    return widget


def _has_ghost_color(widget: preview.CPreview) -> bool:
    """Whether the template's top edge (y 100) is no longer the checker: the outline, antialiased over two rows."""
    image = widget.grab().toImage()
    checker = QColor(*preview.CHECKER).getRgb()[:3]
    return any(image.pixelColor(x, y).getRgb()[:3] != checker for x in range(105, 175) for y in (99, 100))


def test_an_empty_lists_template_is_outlined_and_selects_the_element_that_places_it():
    widget = _widget(is_playing=False)
    assert widget.pick(QPointF(120, 120)) == 7  # the element's own box has no size
    assert widget.pick(QPointF(250, 160)) is None  # only the template takes the click, not the whole list
    assert _has_ghost_color(widget)


def test_play_mode_shows_no_outline_and_takes_no_click_on_it():
    widget = _widget(is_playing=True)
    assert widget.ghosts() == [] and widget.pick(QPointF(120, 120)) is None
    assert not _has_ghost_color(widget)


def test_an_outline_says_why_nothing_is_there():
    widget = _widget(is_playing=False)
    empty = SGhost(UNIT, (200.0, 100.0), UNIT, (80.0, 40.0), 7, "Rows")
    pages = SGhost(UNIT, (80.0, 40.0), UNIT, (80.0, 40.0), 7, "Pages", is_set_at_run_time=True)
    assert widget.ghost_text(empty) != widget.ghost_text(pages)
    assert widget.ghost_text(pages) == tr("ui.set_at_run_time")
