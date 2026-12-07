"""``ScrollRequest`` brings a widget into its panel's viewport; a ``ScrollGroup`` marks the content that scrolls."""

from __future__ import annotations

import pytest
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine import scrollpanel
from annotoolbox.uiengine.components import interactions, scrollrequest
from annotoolbox.uiengine.layout import SClip

VIEW = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (100.0, 100.0))  # the panel's mask: 100 x 100 at the origin


def _panel():
    """A panel with two children, a content 320 high that a ``ScrollGroup`` marks and a decoration."""
    panel = hit("Panel", size=(100.0, 100.0))
    content = hit("Content", at=(0.0, 0.0), size=(100.0, 320.0), parent=panel.trail, clips=(VIEW,))
    decoration = hit("Frame", size=(100.0, 100.0), parent=panel.trail, clips=(VIEW,))
    return panel, content, decoration


def _state(content, offset=0.0):
    return scrollpanel.SPanelScroll(content, 1, offset, 220.0)  # 320 of content in a viewport of 100


def test_the_position_follows_the_widgets_place_in_the_content():
    _, content, _ = _panel()
    first = hit("Row", at=(0.0, 0.0), size=(100.0, 30.0))
    middle = hit("Row", at=(0.0, 145.0), size=(100.0, 30.0))
    last = hit("Row", at=(0.0, 290.0), size=(100.0, 30.0))
    assert scrollrequest.offset_for(_state(content), first) == pytest.approx(0.0)
    assert scrollrequest.offset_for(_state(content), middle) == pytest.approx(220.0 * 145.0 / 290.0)
    assert scrollrequest.offset_for(_state(content), last) == pytest.approx(220.0)  # the last scrolls to the end


def test_the_place_is_the_same_wherever_the_content_stands():
    """The content moved up by 100: the same row asks for the same position."""
    moved = hit("Content", at=(0.0, -100.0), size=(100.0, 320.0), clips=(VIEW,))
    row = hit("Row", at=(0.0, 45.0), size=(100.0, 30.0))  # 145 below the content's top
    assert scrollrequest.offset_for(_state(moved, 100.0), row) == pytest.approx(220.0 * 145.0 / 290.0)


def test_content_that_does_not_overflow_has_nothing_to_scroll_to():
    _, content, _ = _panel()
    state = scrollpanel.SPanelScroll(content, 1, 0.0, 0.0)
    assert scrollrequest.offset_for(state, hit("Row", size=(100.0, 30.0))) is None


def test_a_scroll_group_marks_the_content_of_the_panel():
    panel, content, decoration = _panel()
    frame = frame_of(panel, decoration, content)
    marker = lambda found: found.element.name == "Content"  # noqa: E731
    assert scrollpanel.read(frame, panel, marker).content is content
    assert scrollpanel.read(frame, panel) is None  # by name or by mask neither child is the content


def test_the_event_scrolls_the_panel_that_holds_the_widget(carries):
    panel, content, _ = _panel()
    row = hit("Row", {(4, scrollrequest.REQUEST): True}, at=(0.0, 145.0), size=(100.0, 30.0), parent=content.trail)
    carries("Panel", kinds={"scrollpanel"})
    carries("Content", {scrollrequest.GROUP: 1})
    carries("Row", {scrollrequest.GUID: 4})
    frame = frame_of(panel, content, row)
    out = interactions.fired(None, frame, interactions.SSession(), 0.0)
    ((trail, path, value),) = out.kept
    assert trail == content.trail and path == (scrollpanel.POSITION,)
    assert value[1] == pytest.approx(-220.0 * 145.0 / 290.0)
