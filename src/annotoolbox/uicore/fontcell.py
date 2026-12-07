"""What a font size that is a cell height means: the em the system draws for it.

Start with ``at(face, cell_px)``: the em, the ascent and the line in pixels. ``read(data)`` takes what that needs
from a TrueType file, ``read_heights`` its ``VDMX`` table. The rule: docs/ui/fonts.md "What a size means".
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field
from typing import Protocol

from ..formats import ttfread

NORMAL_WEIGHT = 400  # OS/2's regular weight class: a face that states none


class ICellFace(Protocol):
    """What ``at`` takes of a face: ``SCellFace`` or a record with more beside these."""

    @property
    def units_per_em(self) -> int: ...
    @property
    def ascent(self) -> int: ...
    @property
    def descent(self) -> int: ...
    @property
    def heights(self) -> dict[int, tuple[int, int]]: ...


@dataclass(frozen=True)
class SCellFace:
    """A face's cell in font units (``usWinAscent`` and ``usWinDescent``; the ``hhea`` ascender and descender where
    those are 0), its ``VDMX`` heights (em in pixels -> (top, bottom) pixels) and its OS/2 weight class."""

    units_per_em: int
    ascent: int
    descent: int
    heights: dict[int, tuple[int, int]] = field(default_factory=dict)
    weight: int = NORMAL_WEIGHT


def read(data: bytes) -> SCellFace:
    """A font file's cell; ``ttfread.CTrueTypeError`` for anything but a TrueType font."""
    font = ttfread.read(data)
    os2 = ttfread.table(data, b"OS/2")
    ascent, descent, weight = 0, 0, 0
    if len(os2) >= 78:
        ascent, descent = struct.unpack_from(">HH", os2, 74)  # pattern: ok (length checked)
        weight = struct.unpack_from(">H", os2, 4)[0]  # pattern: ok (length checked)
    if not ascent + descent:
        ascent, descent = font.hhea[0], -font.hhea[1]
    heights = read_heights(ttfread.table(data, b"VDMX"))
    return SCellFace(font.units_per_em, ascent, descent, heights, weight or NORMAL_WEIGHT)


def read_heights(vdmx: bytes) -> dict[int, tuple[int, int]]:
    """The ``VDMX`` table's group for a square pixel (the 1:1 ratio, else the one for every ratio): per em in pixels
    the top and bottom of the glyphs in pixels; empty without the table or for a damaged one."""
    try:
        _version, _records, count = struct.unpack_from(">HHH", vdmx, 0)
        ratios = [struct.unpack_from(">BBBB", vdmx, 6 + 4 * i) for i in range(count)]
        offsets = struct.unpack_from(f">{count}H", vdmx, 6 + 4 * count)
        pick = next((i for i, (_set, x, start, end) in enumerate(ratios) if x == 0 or start <= x <= end), None)
        if pick is None:
            return {}
        size, _first, _last = struct.unpack_from(">HBB", vdmx, offsets[pick])
        rows = (struct.unpack_from(">Hhh", vdmx, offsets[pick] + 4 + 6 * i) for i in range(size))
        return {em: (top, bottom) for em, top, bottom in rows}
    except struct.error:
        return {}


def at(face: ICellFace, cell_px: float) -> tuple[int, int, int]:
    """The em, the ascent and the line (the system's cell) in pixels for a cell height, in whole pixels [I]: by the
    ``VDMX`` table the smallest em whose glyphs are exactly the cell's height, else the largest em whose glyphs fit
    it (as Windows picks); else the cell over the font's cell (without a table, below its first row and past its
    tallest)."""
    cell = max(1, whole(cell_px))
    fitting = [em for em, (top, bottom) in face.heights.items() if top - bottom <= cell]
    if fitting and cell <= max(top - bottom for top, bottom in face.heights.values()):  # the table reaches this cell
        exact = [em for em in fitting if face.heights[em][0] - face.heights[em][1] == cell]
        em = min(exact) if exact else max(fitting)
        top, bottom = face.heights[em]
        return em, top, top - bottom
    em = max(1, whole(cell * face.units_per_em / max(1, face.ascent + face.descent)))
    ascent = whole(face.ascent * em / face.units_per_em)
    return em, ascent, ascent + whole(face.descent * em / face.units_per_em)


def whole(value: float) -> int:
    """To whole pixels, a half up [I: the system's rounding is not read]."""
    return math.floor(value + 0.5)
