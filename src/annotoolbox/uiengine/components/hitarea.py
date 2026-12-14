"""``HitArea``: the shape of the area the mouse reaches on a widget (docs/ui/117/components.md "HitArea"). A widget
without one is reached on its whole rectangle. ``Rect`` is that, ``Circle`` the ellipse in the rectangle,
``RoundedRect`` the rectangle with corners of the radius ``RoundedRectCornerSize`` (an int, in the widget's own units,
not limited to half the box), ``None`` takes no pointer. The shape is not drawn, so the design view is unchanged.
"""

from __future__ import annotations

import math

from .interaction import value

GUID = "1d2ea78a"
SHAPE, CORNER = 0x710AF640, 0x78D10CEE
RECT, ROUNDED, CIRCLE, NONE = 0x5F8E6475, 0x5E81A6C2, 0x55A6C256, 0x59BD8DF4  # halo.HitAreaShape


def shape_of(values: dict, uid: int | None) -> int:
    """The shape a widget's ``HitArea`` has in ``values`` (what the file and the bindings gave it): a rectangle unless said."""
    found = values.get((uid, SHAPE)) if uid is not None else None
    return RECT if found is None else found


def reaches(hit, uid: int | None, x: float, y: float) -> bool:
    """Whether the point (``x``, ``y``) of the widget's own space, known to lie in its rectangle, lies in its hit area."""
    shape = value(hit, uid, SHAPE, RECT)
    width, height = hit.size
    if shape == NONE:
        return False
    if shape == CIRCLE:
        half_x, half_y = width / 2, height / 2
        return ((x - half_x) / half_x) ** 2 + ((y - half_y) / half_y) ** 2 <= 1.0
    if shape == ROUNDED:  # the cross of the two inner strips, else within a radius of a corner circle's centre
        radius = max(0, int(value(hit, uid, CORNER, 0) or 0))
        if radius <= x <= width - radius or radius <= y <= height - radius:
            return True
        centres = (
            (radius, radius),
            (width - radius, radius),
            (radius, height - radius),
            (width - radius, height - radius),
        )
        return any(math.hypot(x - cx, y - cy) <= radius + 1e-9 for cx, cy in centres)
    return True
