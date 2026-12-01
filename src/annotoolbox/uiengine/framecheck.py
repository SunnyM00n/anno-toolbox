"""The layout checks on a placed file: texts wider than their box, pictures past a screen-sized frame and pieces of
one screen over each other (``overlapcheck``), read from the layout engine's frame.

``frame_findings(ctx, frame, is_placed)`` and ``overlap_findings(files, key, frame)`` give ``SFrameFinding`` rows,
each with the rectangles it judged; ``text_overflow`` and ``outside`` are the two rules, ``shown_parts(files)`` the
pictures' shown parts kept per files (``reset``). docs/ui/phoenix-engine.md section 3.4 is the plan.
"""

from __future__ import annotations

import weakref
from collections.abc import Callable
from dataclasses import dataclass, replace

from . import elements, overlapcheck
from .matrices import bounds
from .overlapcheck import SCREEN_WIDTH
from .pictures import CPictures

TOLERANCE_PX = 1.5  # 1080p pixels: a file's rounding and a font's rounded metrics
OUTSIDE_TOLERANCE_PX = 8.0  # a picture this far past the frame is more than a glow
PLACEHOLDER = "Lorem ipsum"  # the text the preview makes up where the game gives one: not to be judged
Rect = tuple[float, float, float, float]


@dataclass(frozen=True)
class SFrameFinding:
    """One finding on a placed file: ``check`` is "text" (wider than its box), "outside" (a picture past the frame),
    "overlap" (two pieces of one screen) or "note" (the engine's own); ``signature`` is what it is without where it
    stands, ``where`` the rectangles it judged (1080p pixels)."""

    check: str
    message: str
    signature: tuple = ()
    where: tuple[Rect, ...] = ()


def text_overflow(needed: float, box: float, is_wrapping: bool, cut: str) -> bool:
    """Whether a one-line text of width ``needed`` runs past a box of ``box`` (a wrapping or cutting label does not)."""
    return not is_wrapping and not cut and box > 0 and needed > box + TOLERANCE_PX


def outside(rect: Rect, frame: tuple[float, float]) -> bool:
    """Whether the rectangle (x0, y0, x1, y1) of a screen-sized frame (0, 0, w, h) lies past it by more than a glow."""
    if frame[0] < SCREEN_WIDTH:
        return False
    return (
        rect[0] < -OUTSIDE_TOLERANCE_PX
        or rect[1] < -OUTSIDE_TOLERANCE_PX
        or rect[2] > frame[0] + OUTSIDE_TOLERANCE_PX
        or rect[3] > frame[1] + OUTSIDE_TOLERANCE_PX
    )


def frame_findings(ctx, frame, is_placed: bool = False) -> list[SFrameFinding]:
    """The engine's notes, the texts wider than their box and the pictures past a screen-sized frame of a placed
    frame (``layout.place``); ``is_placed``: another file places it, so its pictures are judged there."""
    out = [SFrameFinding("note", note) for note in frame.notes]
    for item in frame.items:
        if item.alpha < 0.05 or item.mask:
            continue
        if (
            item.kind == "text"
            and item.style is not None
            and len(item.text.strip()) > 1
            and PLACEHOLDER not in item.text
        ):
            needed = ctx.text_size(item.text, replace(item.style, wrap=False), 0.0)[0]
            box = item.style.plane[0] or item.size[0]
            if text_overflow(needed, box, item.style.wrap, item.style.cut):
                message = f"{item.text[:40]!r} is {needed:.0f} wide in a box of {box:.0f}"
                where = (bounds(item.matrix, *item.size),)
                out.append(SFrameFinding("text", message, ("text", item.text[:40], round(box)), where))
        elif item.kind == "image" and not is_placed and outside(bounds(item.matrix, *item.size), frame.size):
            x0, y0, x1, y1 = (round(value) for value in bounds(item.matrix, *item.size))
            message = f"a picture at ({x0}, {y0}) to ({x1}, {y1}) past the {frame.size} frame"
            out.append(SFrameFinding("outside", message, ("outside", item.image, x1 - x0, y1 - y0),
                                     (bounds(item.matrix, *item.size),)))  # fmt: skip
    return out


def overlap_findings(files, key: str, frame, alternatives: frozenset[str] = frozenset(),
                     layered: frozenset[frozenset[str]] = frozenset(),
                     game_placed: frozenset[str] = frozenset()) -> list[SFrameFinding]:  # fmt: skip
    """The pieces of a placed screen that overlap where they should not (``overlapcheck``), one finding a pair, a
    picture judged where its pixels show; ``alternatives``, ``layered`` and ``game_placed`` as ``overlapcheck``
    takes them."""
    screen = overlapcheck.pieces(frame, instance_namer(files, key, frame), game_placed)
    return [
        SFrameFinding(
            "overlap", overlapcheck.describe(a, b), ("overlap", a.kind, a.name, b.kind, b.name), (a.rect, b.rect)
        )  # fmt: skip
        for a, b in overlapcheck.faults(screen, alternatives, layered, shown_parts(files))
    ]


_g_parts: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # the UI files -> their pictures' shown parts


def shown_parts(files) -> overlapcheck.CShownParts:
    """The shown parts of the pictures of ``files`` (``overlapcheck.CShownParts``), kept while the files are."""
    if files not in _g_parts:
        _g_parts[files] = overlapcheck.CShownParts(CPictures(files))
    return _g_parts[files]


def reset() -> None:
    """Forget the kept shown parts (``shown_parts``)."""
    _g_parts.clear()


def frame_keys(key: str, frame) -> set[str]:
    """The widget files a placed frame is made of: the file itself and every file placed in it."""
    keys, stack = {key}, list(frame.spans)
    while stack:
        span = stack.pop()
        keys.add(span.key)
        stack += span.inner
    return keys


def instance_namer(files, key: str, frame) -> Callable[[object], str]:
    """A placing's name (``playstate.SSpan``): the instance's name in the file that places it, a list's copy with
    its index; the placed file's key where the instance has no name."""
    names: dict[str, str] = {}
    for file_key in sorted(frame_keys(key, frame)):
        root = files.root(file_key)
        for element in elements.tree(root).walk() if root is not None else ():
            if element.guid and element.named:
                names.setdefault(element.guid, element.name)

    def name_of(span) -> str:
        guid, index = span.trail[-1] if span.trail else ("", None)
        name = names.get(guid or "", span.key[:13])
        return name if index is None else f"{name}[{index}]"

    return name_of
