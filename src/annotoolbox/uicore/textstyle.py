"""How a text is drawn: its style, and what a glyph face answers for it.

``STextStyle`` is what an engine fills and a backend draws; the engine reads ``font``, ``family`` and ``face`` as its
own data (``IMetrics``). ``EAlign`` and ``EVerticalAlign`` name its alignments, ``aligned_offset`` places by one.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .linebreak import SSized
    from .textruns import STextRun

DEFAULT_LEADING = 1.2  # the step from one line to the next, in font sizes


class EAlign(IntEnum):
    """Where a line stands across its room, numbered as 117's ``AlignmentX``."""

    LEFT = 0
    CENTER = 1
    RIGHT = 2
    JUSTIFY = 3


class EVerticalAlign(IntEnum):
    """Where a text stands down its room, numbered as 117's ``AlignmentY``."""

    TOP = 0
    CENTER = 1
    BASELINE = 2
    BOTTOM = 3


def aligned_offset(free: float, align: int) -> float:
    """How far ``align`` (an ``EAlign``) moves something from the start of a room with ``free`` left over; a
    justified line starts at the start."""
    if align == EAlign.CENTER:
        return free / 2
    return free if align == EAlign.RIGHT else 0.0


class IFace(Protocol):
    """The glyph data that measures and draws a font."""

    def sized(self, size: float, is_tabular: bool = False, has_ligatures: bool = True) -> SSized:
        """The widths of the face at a font size, as the line breaker takes them."""
        ...


@dataclass
class STextStyle:
    size: float = 24.0
    color: tuple[int, int, int] = (255, 255, 255)
    is_bold: bool = False
    is_italic: bool = False
    shadow: tuple | None = None  # (rgb, alpha, distance, angle)
    outline: tuple | None = None  # (rgb, alpha)
    align: int = EAlign.LEFT
    is_wrapping: bool = False
    is_clipping: bool = False
    font: str | None = None  # the key the engine's metrics resolve (a localized font's GUID, a font table name)
    family: str | None = None  # the Qt family drawing it (fonts.CGameFonts), None: a stand-in
    leading: float = DEFAULT_LEADING
    outline_size: float = 0.0  # in font sizes
    cut: str = ""  # past the plane's width: "", "character" or "ellipsis"
    vcut: str = ""  # past its height: "", "line" or "ellipsis"
    valign: int = EVerticalAlign.TOP
    plane: tuple[float, float] = (0.0, 0.0)  # the rectangle the text aligns in, the label's own units
    origin: tuple[float, float] = (0.0, 0.0)  # where the label's box starts in the plane
    shown: tuple[float, float] = (0.0, 0.0)  # the shown text's size, the label's own units
    is_html: bool = False  # the text carries markup that the engine reads before measuring [I]
    face: IFace | None = None  # the glyph data that measures and draws it; None: its font file does
    numbers_style: int = 0  # 3 and 4: tabular figures
    has_standard_ligatures: bool = True
    inline: tuple[tuple[float, float] | None, ...] = ()  # the pictures inside the text, None: of unknown size
    runs: tuple[STextRun, ...] = ()  # the measured text in runs of one look; (): one look (``textruns``)
