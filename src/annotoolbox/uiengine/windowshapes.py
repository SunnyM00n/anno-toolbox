"""The game windows a Phoenix scene can be placed in, and what the layout takes from one.

``SHAPES`` lists them, the file's own reference (1920 x 1080) first (``uicore.windows`` has the shape and the lookup);
``apply(ctx, shape)`` sets the context's ``m_window_aspect`` and ``m_window_height_px`` (the root's stretch per axis,
and what the Fixed cancel modes divide by). docs/ui/117/layout.md "The space" says what the window changes.
"""

from __future__ import annotations

from ..uicore import windows
from ..uicore.windows import SWindowShape

# [I] common screen sizes of each ratio the game runs at; others in use are 2560 x 1440, 2560 x 1080 and
# 1920 x 1200 (docs/ui/phoenix-engine.md section 4)
SHAPES = (
    SWindowShape("16:9"),
    SWindowShape("16:9", 1920, 1080),
    SWindowShape("16:9", 2560, 1440),
    SWindowShape("16:9", 3840, 2160),
    SWindowShape("21:9", 2560, 1080),
    SWindowShape("21:9", 3440, 1440),
    SWindowShape("32:9", 5120, 1440),
    SWindowShape("16:10", 1920, 1200),
    SWindowShape("16:10", 2560, 1600),
    SWindowShape("4:3", 1600, 1200),
)


def view_values(shape: SWindowShape) -> dict[str, float]:
    """A shape's values by the names of the context's fields without ``m_`` (what a window's view switches take)."""
    values = windows.view_values(shape)
    return {"window_aspect": values["aspect"], "window_height_px": values["height_px"]}


def apply(ctx, shape: SWindowShape) -> None:
    """Place in ``shape``: the root stretched to its ratio, the Fixed cancel modes dividing by its height."""
    ctx.m_window_aspect = shape.aspect
    ctx.m_window_height_px = float(shape.height_px)
