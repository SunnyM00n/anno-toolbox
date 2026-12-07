"""Pieces of one screen that overlap where they should not, read from the layout engine's placed frame: tiles over
tiles, a frame over a neighbour's label, a label cut by a neighbour.

``pieces(frame, name_of)`` cuts a placed frame (``drawlist.SFrame``) into the pieces of its screen; ``faults``
pairs the pieces that overlap without one holding the other, a picture judged by the part of it that shows
(``CShownParts``). An engine's frame checks run it over a placed file; docs/ui/phoenix-engine.md section 3.4 is the rule.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace

from .interfaces import ISpan
from .matrices import IDENTITY, Bounds, apply, bounds
from .textstyle import aligned_offset

SCREEN_WIDTH = 1000.0  # a frame this wide is a screen-sized panel: a smaller one is a widget whose glow runs out of it
OVERLAP_PX = 2.0  # [I] 1080p pixels two pieces may share at an edge: a file's rounding, a frame's soft rim
SHOWN_ALPHA = 0.05  # an item fainter than this is not seen (a hover glow at rest)
FILE, LABEL, PICTURE = "file", "label", "picture"
QUOTED_CHARS = 40  # as much of a label's text as a finding quotes
# the pairs judged: placed files (tiles, buttons) against each other and against labels, and a label against anything
# that is not its own; two pictures of one screen may overlap (art layers its bars, lines and backgrounds)
JUDGED = {frozenset({FILE}), frozenset({FILE, LABEL}), frozenset({LABEL}), frozenset({LABEL, PICTURE})}


@dataclass(frozen=True)
class SScreenPiece:
    """One piece of a screen: a widget file placed on it (all it draws), or a label or picture of the screen itself."""

    kind: str  # FILE, LABEL or PICTURE
    name: str  # the placing instance's name, the label's text or the picture's asset
    rect: Bounds  # what it draws, in the frame's 1080p pixels
    instance: str = ""  # a placed file's instance GUID
    item: object = field(default=None, compare=False, repr=False)  # a picture's draw item: where its pixels show


def clipped(rect: Bounds, clips) -> Bounds | None:
    """The part of ``rect`` its masks let through (each mask's rectangle); None when nothing is left."""
    x0, y0, x1, y1 = rect
    for clip in clips:
        cx0, cy0, cx1, cy1 = bounds(clip.matrix, *clip.size)
        x0, y0, x1, y1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None


def item_rect(item) -> Bounds | None:
    """Where a draw item shows: its box after its masks, a one-line text narrowed to the text as aligned in its box;
    None for a mask, a hidden or faint item."""
    if item.is_mask or item.alpha < SHOWN_ALPHA or item.kind not in ("image", "text", "video", "box"):
        return None
    rect = bounds(item.matrix, *item.size)
    style = item.style if item.kind == "text" else None
    shown_width = style.shown[0] if style is not None and not style.is_wrapping else 0.0
    if style is not None and 0.0 < shown_width < rect[2] - rect[0]:  # a box wider than its text: only it can be cut
        spare = rect[2] - rect[0] - shown_width
        left = rect[0] + aligned_offset(spare, style.align)
        rect = (left, rect[1], left + shown_width, rect[3])
    return clipped(rect, item.clips)


WHOLE = (0.0, 0.0, 1.0, 1.0)  # a picture's part that shows all of it: x0, y0, x1, y1 as fractions of its box


def shown_rect(item, part: Bounds | None) -> Bounds | None:
    """Where the ``part`` of a picture that shows (``CShownParts``; None: nothing) lies on the screen, after its masks.
    A nine-slice picture or one drawn from a part of its texture keeps its whole box: its pixels do not map one to one."""
    if part is None:
        return None
    if item.nine is not None or item.uv.matrix != IDENTITY:
        return item_rect(item)
    width, height = item.size
    corners = [apply(item.matrix, x * width, y * height) for x in (part[0], part[2]) for y in (part[1], part[3])]
    xs, ys = [corner[0] for corner in corners], [corner[1] for corner in corners]
    return clipped((min(xs), min(ys), max(xs), max(ys)), item.clips)


class CShownParts:
    """The part of each picture that shows: the box round its pixels at least ``SHOWN_ALPHA`` opaque with the item's
    alpha, from the game's texture (an ``IPictureSource``); a picture the game lacks counts whole: a deco
    layer of a faint glow over a screen's top then does not cut the title under it."""

    def __init__(self, pictures) -> None:
        self.m_pictures = pictures
        self._m_profiles: dict[str, tuple] = {}  # picture key -> the most opaque pixel of each row and column

    def __call__(self, item) -> Bounds | None:
        picture = self.m_pictures.get(item.picture, item.size) if item.kind == "image" else None
        if picture is None or not picture.width or not picture.height:
            return WHOLE
        if picture.key not in self._m_profiles:
            alpha = picture.rgba[:, :, 3]
            self._m_profiles[picture.key] = (alpha.max(axis=1), alpha.max(axis=0))
        rows, columns = self._m_profiles[picture.key]
        need = SHOWN_ALPHA * 255 / max(item.alpha, SHOWN_ALPHA)
        ys, xs = (rows >= need).nonzero()[0], (columns >= need).nonzero()[0]
        if not len(ys) or not len(xs):
            return None
        width, height = picture.width, picture.height
        return (xs[0] / width, ys[0] / height, (xs[-1] + 1) / width, (ys[-1] + 1) / height)


def union(rects: list[Bounds]) -> Bounds | None:
    if not rects:
        return None
    return min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects)


def pieces(frame, name_of: Callable[[ISpan], str], game_placed: frozenset[str] = frozenset()) -> list[SScreenPiece]:
    """The pieces of a placed frame's screen: each widget file placed on it as one piece, unless it is a screen
    itself (``SCREEN_WIDTH`` wide or more: a page, a panel of the scene), whose pieces join this one's; the screen's
    own labels and pictures each a piece. ``name_of(span)`` names a placing (``interfaces.ISpan``). A placing whose
    instance is in ``game_placed`` (a binding writes its position at run time) is no piece: the engine placed it
    where the file says, which is not where the game puts it."""
    out: list[SScreenPiece] = []

    def own(i: int) -> None:
        item = frame.items[i]
        rect = item_rect(item)
        if rect is not None and item.kind == "text":
            out.append(SScreenPiece(LABEL, item.text.strip()[:QUOTED_CHARS], rect))
        elif rect is not None:
            out.append(
                SScreenPiece(
                    PICTURE,
                    (item.picture.origin or item.picture.name if item.picture else None) or item.kind,
                    rect,
                    item=item,
                )
            )

    def walk(start: int, end: int, spans) -> None:
        inside: set[int] = set()
        for span in spans:
            first, last = start + span.items[0], start + span.items[1]
            inside.update(range(first, last))
            rect = union([r for r in (item_rect(frame.items[i]) for i in range(first, last)) if r is not None])
            if rect is not None and rect[2] - rect[0] >= SCREEN_WIDTH:
                walk(first, last, span.inner)
            elif rect is not None:
                instance = (span.trail[-1][0] or "") if span.trail else ""
                if instance in game_placed:
                    continue
                out.append(SScreenPiece(FILE, name_of(span), rect, instance))
        for i in range(start, end):
            if i not in inside:
                own(i)

    walk(0, len(frame.items), frame.spans)
    return out


def overlap(a: Bounds, b: Bounds) -> tuple[float, float] | None:
    """The width and height two rectangles share, None when it is no more than an edge (``OVERLAP_PX``)."""
    width, height = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return (width, height) if width > OVERLAP_PX and height > OVERLAP_PX else None


def holds(outer: Bounds, inner: Bounds) -> bool:
    """Whether ``inner`` lies within ``outer`` (to ``OVERLAP_PX``): a frame and its label, a background and what sits
    on it."""
    return (
        inner[0] >= outer[0] - OVERLAP_PX
        and inner[1] >= outer[1] - OVERLAP_PX
        and inner[2] <= outer[2] + OVERLAP_PX
        and inner[3] <= outer[3] + OVERLAP_PX
    )


def is_fault(a: SScreenPiece, b: SScreenPiece) -> bool:
    """Whether two pieces of one screen overlap where they should not: a judged pair (``JUDGED``) that shares more
    than an edge, and neither holds the other."""
    if frozenset({a.kind, b.kind}) not in JUDGED or overlap(a.rect, b.rect) is None:
        return False
    return not holds(a.rect, b.rect) and not holds(b.rect, a.rect)


def faults(
    screen: list[SScreenPiece],
    alternatives: frozenset[str] = frozenset(),
    layered: frozenset[frozenset[str]] = frozenset(),
    shown_part: Callable[[object], Bounds | None] | None = None,
) -> list[tuple[SScreenPiece, SScreenPiece]]:
    """Every pair of pieces that overlap where they should not (``is_fault``), in the screen's order. Two placed
    files whose instances are both ``alternatives`` never show together (one object menu panel at a time); two that
    are a pair of ``layered`` lie over each other by design (a strip that slides out from under a bar). A
    ``shown_part`` (``CShownParts``) judges a picture of such a pair again by where its
    pixels show, and the pair keeps those rectangles; None judges it by its box."""
    out = []
    for i, a in enumerate(screen):
        for b in screen[i + 1 :]:
            if not is_fault(a, b) or (a.instance in alternatives and b.instance in alternatives):
                continue
            if frozenset({a.instance, b.instance}) in layered:
                continue
            a_seen, b_seen = (seen(piece, shown_part) for piece in (a, b))
            if a_seen is not None and b_seen is not None and is_fault(a_seen, b_seen):
                out.append((a_seen, b_seen))
    return out


def seen(piece: SScreenPiece, shown_part: Callable[[object], Bounds | None] | None) -> SScreenPiece | None:
    """A picture piece narrowed to where its pixels show (None: nowhere); any other piece as it is."""
    if shown_part is None or piece.kind != PICTURE or piece.item is None:
        return piece
    rect = shown_rect(piece.item, shown_part(piece.item))
    return None if rect is None else replace(piece, rect=rect)


def describe(a: SScreenPiece, b: SScreenPiece) -> str:
    """A fault as the report says it: both pieces and the part they share."""
    width, height = overlap(a.rect, b.rect) or (0.0, 0.0)
    x, y = max(a.rect[0], b.rect[0]), max(a.rect[1], b.rect[1])
    return f"{a.kind} {a.name!r} and {b.kind} {b.name!r} overlap by {width:.0f} x {height:.0f} at ({x:.0f}, {y:.0f})"
