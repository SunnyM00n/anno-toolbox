"""``uicore/windows``: a shape's name, ratio and view values, and a kept name finding its shape again."""

from __future__ import annotations

from annotoolbox.uicore import windows
from annotoolbox.uicore.windows import SWindowShape

SHAPES = (SWindowShape("16:9"), SWindowShape("21:9", 2560, 1080), SWindowShape("16:9", 2560, 1440))


def test_a_shape_is_named_by_its_size_and_the_reference_by_its_word():
    assert [shape.name for shape in SHAPES] == [windows.REFERENCE, "2560x1080", "2560x1440"]
    assert (SHAPES[0].aspect, SHAPES[1].aspect) == (0.0, 2560 / 1080)


def test_a_kept_name_finds_its_shape_and_an_unknown_name_the_reference():
    assert windows.find(SHAPES, "2560x1440") is SHAPES[2]
    assert windows.find(SHAPES, "1x1") is SHAPES[0]


def test_the_view_values_are_the_ratio_and_the_height():
    assert windows.view_values(SHAPES[2]) == {"window_aspect": 2560 / 1440, "window_height_px": 1440.0}
