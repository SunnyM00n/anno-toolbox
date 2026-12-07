"""Where an infotip stands: the alignment pair's points on the area and the tip, the screen's edges."""

from __future__ import annotations

import pytest

from annotoolbox.uiengine import infotipplace

AREA = (100.0, 200.0, 140.0, 240.0)


@pytest.mark.parametrize(
    ("name", "point"),
    [("Left", (100.0, 220.0)), ("Right", (140.0, 220.0)), ("Top", (120.0, 200.0)), ("Bottom", (120.0, 240.0)),
     ("TopLeft", (100.0, 200.0)), ("BottomRight", (140.0, 240.0)), ("Center", (120.0, 220.0))],
)  # fmt: skip
def test_a_direction_names_a_point_of_the_box(name, point):
    assert infotipplace.anchor(AREA, name) == point


def test_a_name_that_is_no_direction_has_no_point():
    assert infotipplace.anchor(AREA, "") is None and infotipplace.anchor(AREA, "Sideways") is None


def test_the_tips_point_sits_on_the_areas_point():
    # the tip's left edge on the area's right edge: it stands to the right, centred on the area's height
    assert infotipplace.position(AREA, (60.0, 20.0), "Right", "Left", (800.0, 600.0)) == (140.0, 210.0)
    # its bottom on the area's top: it stands above
    assert infotipplace.position(AREA, (60.0, 20.0), "Top", "Bottom", (800.0, 600.0)) == (90.0, 180.0)


def test_the_tip_is_kept_inside_the_screen():
    assert infotipplace.position(AREA, (60.0, 20.0), "Right", "Left", (150.0, 600.0))[0] == 90.0
    assert infotipplace.position((0.0, 0.0, 10.0, 10.0), (60.0, 20.0), "Left", "Right", (800.0, 600.0))[0] == 0.0


def test_a_tip_with_no_alignment_hangs_below_and_right_of_the_pointer_or_the_areas_corner():
    gap = infotipplace.POINTER_GAP_PX
    assert infotipplace.position(AREA, (60.0, 20.0), "", "", (800.0, 600.0)) == (140.0 + gap, 240.0 + gap)
    assert infotipplace.position(AREA, (60.0, 20.0), "Right", "", (800.0, 600.0), (300.0, 300.0)) == (
        300.0 + gap,
        300.0 + gap,
    )


def test_a_tip_that_follows_the_pointer_puts_the_point_its_alignment_names_on_the_pointer():
    size, pointer, screen = (60.0, 20.0), (300.0, 300.0), (800.0, 600.0)
    assert infotipplace.position(AREA, size, "Right", "Top", screen, pointer) == (270.0, 300.0)  # its top edge middle
    assert infotipplace.position(AREA, size, "", "BottomRight", screen, pointer) == (240.0, 280.0)
    assert infotipplace.position(AREA, size, "", "Center", screen, pointer) == (270.0, 290.0)
