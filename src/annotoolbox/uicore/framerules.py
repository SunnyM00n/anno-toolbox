"""The two layout checks a placed frame answers by itself: a text wider than its box, a picture past a screen-sized
frame.

``frame_findings(measure, frame, is_placed)`` is the entry, ``measure`` the engine's size of a text in a style;
``text_overflow`` and ``outside`` are the rules. Pieces over each other are ``overlapcheck``'s.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from .drawlist import SFrame
from .matrices import Bounds, bounds
from .overlapcheck import QUOTED_CHARS, SCREEN_WIDTH, SHOWN_ALPHA
from .textstyle import STextStyle

TOLERANCE_PX = 1.5  # 1080p pixels: a file's rounding and a font's rounded metrics
OUTSIDE_TOLERANCE_PX = 8.0  # a picture this far past the frame is more than a glow
PLACEHOLDER = "Lorem ipsum"  # the text the preview makes up where the game gives one: not to be judged


@dataclass(frozen=True)
class SFrameFinding:
    """One finding on a placed file: ``check`` is "text" (wider than its box), "outside" (a picture past the frame),
    "overlap" (two pieces of one screen) or "note" (the engine's own); ``signature`` is what it is without where it
    stands, ``where`` the rectangles it judged (1080p pixels)."""

    check: str
    message: str
    signature: tuple = ()
    where: tuple[Bounds, ...] = ()


def text_overflow(needed: float, box: float, is_wrapping: bool, cut: str) -> bool:
    """Whether a one-line text of width ``needed`` runs past a box of ``box`` (a wrapping or cutting label does not)."""
    return not is_wrapping and not cut and box > 0 and needed > box + TOLERANCE_PX


def outside(rect: Bounds, frame: tuple[float, float]) -> bool:
    """Whether the rectangle (x0, y0, x1, y1) of a screen-sized frame (0, 0, w, h) lies past it by more than a glow."""
    if frame[0] < SCREEN_WIDTH:
        return False
    return (
        rect[0] < -OUTSIDE_TOLERANCE_PX
        or rect[1] < -OUTSIDE_TOLERANCE_PX
        or rect[2] > frame[0] + OUTSIDE_TOLERANCE_PX
        or rect[3] > frame[1] + OUTSIDE_TOLERANCE_PX
    )


def frame_findings(
    measure: Callable[[str, STextStyle, float], tuple[float, float]], frame: SFrame, is_placed: bool = False
) -> list[SFrameFinding]:
    """The engine's notes, the texts wider than their box and the pictures past a screen-sized frame of a placed
    frame; ``is_placed``: another file places it, so its pictures are judged there."""
    out = [SFrameFinding("note", note) for note in frame.notes]
    for item in frame.items:
        if item.alpha < SHOWN_ALPHA or item.is_mask:
            continue
        if (
            item.kind == "text"
            and item.style is not None
            and len(item.text.strip()) > 1
            and PLACEHOLDER not in item.text
        ):
            needed = measure(item.text, replace(item.style, is_wrapping=False), 0.0)[0]
            box = item.style.plane[0] or item.size[0]
            if text_overflow(needed, box, item.style.is_wrapping, item.style.cut):
                message = f"{item.text[:QUOTED_CHARS]!r} is {needed:.0f} wide in a box of {box:.0f}"
                where = (bounds(item.matrix, *item.size),)
                out.append(SFrameFinding("text", message, ("text", item.text[:QUOTED_CHARS], round(box)), where))
        elif item.kind == "image" and not is_placed and outside(bounds(item.matrix, *item.size), frame.size):
            x0, y0, x1, y1 = (round(value) for value in bounds(item.matrix, *item.size))
            message = f"a picture at ({x0}, {y0}) to ({x1}, {y1}) past the {frame.size} frame"
            origin = item.picture.origin if item.picture else None
            out.append(SFrameFinding("outside", message, ("outside", origin, x1 - x0, y1 - y0),
                                     (bounds(item.matrix, *item.size),)))  # fmt: skip
    return out
