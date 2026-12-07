"""``HitArea``: the shape the pointer reaches on a widget, and the hit test that uses it."""

from __future__ import annotations

import pytest
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine import playinput
from annotoolbox.uiengine.components import hitarea

UID = 5


def _shaped(shape, corner=0):
    return hit("Area", {(UID, hitarea.SHAPE): shape, (UID, hitarea.CORNER): corner})


def test_a_widget_without_a_shape_is_reached_on_its_whole_rectangle():
    assert hitarea.reaches(hit("Area"), UID, 1.0, 1.0)
    assert hitarea.reaches(_shaped(hitarea.RECT), UID, 99.0, 99.0)


def test_a_circle_is_reached_inside_the_ellipse_only():
    area = _shaped(hitarea.CIRCLE)
    assert hitarea.reaches(area, UID, 50.0, 50.0)
    assert not hitarea.reaches(area, UID, 2.0, 2.0)  # the corner of the box


def test_a_rounded_rectangle_cuts_its_corners():
    area = _shaped(hitarea.ROUNDED, 20)
    assert hitarea.reaches(area, UID, 50.0, 1.0)
    assert not hitarea.reaches(area, UID, 1.0, 1.0)
    assert hitarea.reaches(area, UID, 15.0, 15.0)


def test_a_corner_radius_is_not_cut_back_to_half_the_box():
    """The game takes the radius as it is: past half a box the strips are empty and the four circles cover it."""
    area = _shaped(hitarea.ROUNDED, 80)  # in a box of 100 x 100
    assert hitarea.reaches(area, UID, 0.0, 0.0)  # within 80 of the circle at (20, 20)
    assert hitarea.reaches(area, UID, 50.0, 50.0)
    assert not hitarea.reaches(_shaped(hitarea.ROUNDED, 40), UID, 1.0, 1.0)


def test_a_shape_of_none_is_reached_nowhere():
    assert not hitarea.reaches(_shaped(hitarea.NONE), UID, 50.0, 50.0)


@pytest.mark.parametrize(("point", "reached"), [((50.0, 50.0), True), ((2.0, 2.0), False)])
def test_the_hit_test_follows_the_shape(carries, point, reached):
    carries("Area", {hitarea.GUID: UID})
    frame = frame_of(_shaped(hitarea.CIRCLE))
    assert bool(playinput.under(frame, *point, ctx=True)) is reached
    assert playinput.under(frame, *point)  # without a context the rectangle counts, as before
