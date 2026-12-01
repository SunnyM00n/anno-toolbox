"""The game windows a scene is placed in (uiengine/windowshapes): a shape's ratio and height reach the layout context,
a kept name finds its shape again."""

from annotoolbox.uiengine import windowshapes
from annotoolbox.uiengine.layoutcontext import CContext


def test_a_shape_sets_the_ratio_and_the_height_the_layout_takes():
    ctx = CContext(None)
    wide = windowshapes.find("2560x1080")
    assert (wide.ratio, wide.aspect) == ("21:9", 2560 / 1080)
    windowshapes.apply(ctx, wide)
    assert (ctx.m_window_aspect, ctx.m_window_height_px) == (2560 / 1080, 1080.0)
    windowshapes.apply(ctx, windowshapes.SHAPES[0])
    assert (ctx.m_window_aspect, ctx.m_window_height_px) == (0.0, 0.0)  # the file's own reference
    assert windowshapes.view_values(windowshapes.find("2560x1440")) == {"window_aspect": 2560 / 1440,
                                                                        "window_height_px": 1440.0}  # fmt: skip


def test_every_shape_has_its_own_name_and_an_unknown_name_is_the_reference():
    names = [shape.name for shape in windowshapes.SHAPES]
    assert len(set(names)) == len(names) and names[0] == windowshapes.REFERENCE
    assert windowshapes.find("1x1") is windowshapes.SHAPES[0]
