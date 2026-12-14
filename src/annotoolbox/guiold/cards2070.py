"""A card layout of 2070's interface changing pages: the transition types 0 to 11 as each card's looks over time.

Start at ``card_looks(kind, share, size)``: how the old and the new card are drawn when ``share`` of the transition's
time has passed. The types and curves are the game's own [E]; a flip is a tilt of the cards, drawn by ``tilt2070``
(docs/ui/old-gui-engine.md §1.3).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .curves2070 import ease

FLIP_CURVE, SLIDE_CURVE = 3, 17  # quadratic in-out; back out
CROSS_FADE = 3
KEPT = (4, 5, 6, 7)  # both cards shown for the duration, then the old one hidden
# down, up, right, left: the way both cards move, in layout sizes
SLIDES = {8: (0.0, 1.0), 9: (0.0, -1.0), 10: (1.0, 0.0), 11: (-1.0, 0.0)}
FLIPS = {1: "x", 2: "y"}  # the axis a card is squeezed along: about the vertical axis, about the horizontal one


@dataclass(frozen=True)
class SCardLook:
    """How a card is drawn: shown or not, its alpha, its move from its place, its squeeze about its centre and its
    tilt (``XROT``, ``YROT`` in radians: the card must be an effect panel, ``tilt2070``)."""

    is_visible: bool = True
    alpha: float = 1.0
    offset: tuple[float, float] = (0.0, 0.0)
    scale: tuple[float, float] = (1.0, 1.0)
    tilt: tuple[float, float] = (0.0, 0.0)


HIDDEN, PLAIN = SCardLook(is_visible=False), SCardLook()


def _about(kind: int, angle: float) -> tuple[float, float]:
    """(``XROT``, ``YROT``) of a card turned ``angle`` about the axis a flip type names (1 the vertical one)."""
    return (0.0, angle) if FLIPS[kind] == "x" else (angle, 0.0)


def lasts(kind: int, is_flipping: bool = True) -> bool:
    """Whether a transition of this type takes time: 0 and unknown types switch at once, and a flip does so for cards
    that are no effect panels (``flips`` False)."""
    return kind == CROSS_FADE or kind in KEPT or kind in SLIDES or (kind in FLIPS and is_flipping)


def card_looks(
    kind: int, share: float, size: tuple[float, float], is_flipping: bool = True
) -> tuple[SCardLook, SCardLook]:
    """(old card, new card) when ``share`` (0 to 1) of the transition's time has passed; ``size`` is the layout's
    client size, ``flips`` whether both cards are effect panels."""
    if share >= 1.0 or not lasts(kind, is_flipping):
        return HIDDEN, PLAIN
    if kind in KEPT:
        return PLAIN, PLAIN
    if kind == CROSS_FADE:
        done = ease(FLIP_CURVE, share)
        return SCardLook(alpha=1.0 - done), SCardLook(alpha=done)
    if kind in FLIPS:
        # old turns 0 to pi, new pi to 2 pi: the one facing the screen shows, tilted by what is left to a whole turn [I]
        angle = math.pi * ease(FLIP_CURVE, share)
        if math.cos(angle) > 0:
            return SCardLook(tilt=_about(kind, angle)), HIDDEN
        return HIDDEN, SCardLook(tilt=_about(kind, angle - math.pi))
    way, done = SLIDES[kind], ease(SLIDE_CURVE, share)
    old = (way[0] * size[0] * done, way[1] * size[1] * done)
    new = (way[0] * size[0] * (done - 1.0), way[1] * size[1] * (done - 1.0))
    return SCardLook(offset=old), SCardLook(offset=new)
