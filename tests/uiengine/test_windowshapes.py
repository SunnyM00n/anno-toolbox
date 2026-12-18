"""The shapes of the Phoenix games' windows (uiengine/windowshapes): a shape's ratio and height reach the layout
context, and each has a name of its own, the file's reference first."""

from annotoolbox.uicore import windows
from annotoolbox.uiengine import windowshapes
from annotoolbox.uiengine.layoutcontext import CContext


def test_a_shape_sets_the_ratio_and_the_height_the_layout_takes():
    ctx = CContext(None)
    wide = windows.find(windowshapes.SHAPES, "2560x1080")
    assert (wide.ratio, wide.aspect) == ("21:9", 2560 / 1080)
    windowshapes.apply(ctx, wide)
    assert (ctx.m_window_aspect, ctx.m_window_height_px) == (2560 / 1080, 1080.0)
    windowshapes.apply(ctx, windowshapes.SHAPES[0])
    assert (ctx.m_window_aspect, ctx.m_window_height_px) == (0.0, 0.0)  # the file's own reference


def test_the_view_values_carry_the_contexts_field_names():
    wide = windows.find(windowshapes.SHAPES, "2560x1080")
    assert windowshapes.view_values(wide) == {"window_aspect": 2560 / 1080, "window_height_px": 1080.0}


def test_every_shape_has_its_own_name_and_the_reference_comes_first():
    names = [shape.name for shape in windowshapes.SHAPES]
    assert len(set(names)) == len(names) and names[0] == windows.REFERENCE
