"""Where an infotip stands: its alignment pair puts one point of the tip on one point of the area it hangs on
(``halo.InfoTipDirection``: an edge's middle, a corner or the centre), and the tip is kept inside the screen.

``position`` is the entry. The tip's point named by ``InfoTipAlignment`` sits on the anchor ([E], 2026-12-06:
``Top`` is the tip's top edge middle, so the tip hangs below the anchor); the area's point named by
``AreaAlignment`` is [I]; where the game keeps the tip on the screen is not read (the preview slides it) [I].
docs/ui/117/tooltips.md "The infotip in the preview".
"""

from __future__ import annotations

# the fraction of the box (x, y) each name stands for
FRACTIONS = {"Left": (0.0, 0.5), "Right": (1.0, 0.5), "Top": (0.5, 0.0), "Bottom": (0.5, 1.0),
             "TopLeft": (0.0, 0.0), "TopRight": (1.0, 0.0), "BottomLeft": (0.0, 1.0), "BottomRight": (1.0, 1.0),
             "Center": (0.5, 0.5)}  # fmt: skip
POINTER_GAP_PX = 16.0  # [I] where a tip with no alignment of its own hangs from the pointer


def anchor(box: tuple[float, float, float, float], name: str) -> tuple[float, float] | None:
    """The point of ``box`` (left, top, right, bottom) a direction names; None for a name that is none."""
    fraction = FRACTIONS.get(name)
    if fraction is None:
        return None
    left, top, right, bottom = box
    return left + (right - left) * fraction[0], top + (bottom - top) * fraction[1]


def position(
    area: tuple[float, float, float, float],
    size: tuple[float, float],
    area_alignment: str,
    tip_alignment: str,
    bounds: tuple[float, float],
    pointer: tuple[float, float] | None = None,
) -> tuple[float, float]:
    """The top left of a tip of ``size``: its ``tip_alignment`` point on the anchor, the ``area_alignment`` point of
    ``area`` or the ``pointer`` of a tip that follows it [E, 2026-12-06], kept inside ``bounds`` (the screen's width
    and height). Without a name for either point the tip hangs below and right of the pointer, or of the area's bottom
    right corner."""
    width, height = size
    on_area = anchor(area, area_alignment) if pointer is None else pointer
    own = anchor((0.0, 0.0, width, height), tip_alignment)
    if on_area is not None and own is not None:
        x, y = on_area[0] - own[0], on_area[1] - own[1]
    else:
        base = pointer if pointer is not None else (area[2], area[3])
        x, y = base[0] + POINTER_GAP_PX, base[1] + POINTER_GAP_PX
    return max(0.0, min(x, bounds[0] - width)), max(0.0, min(y, bounds[1] - height))
