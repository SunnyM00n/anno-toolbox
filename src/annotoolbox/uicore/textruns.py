"""A laid text's lines in runs of one look, and where each run and picture stands: what a drawing backend and an
engine that places a text's pictures share.

``STextRun`` is one run of the measured text (a picture inside it is a run of its stand-in character); the entries are
``placed_lines`` (each line's box below the text's top, aligned in the plane) and ``pieces`` (one line cut at its runs).
The line breaks are ``linebreak``'s; docs/ui/117/layout.md "Rich text" has the rules.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from . import linebreak
from .linebreak import INLINE, INLINE_MAX, SLines, SSized
from .textstyle import aligned_offset

# Synthetic bold and italic [I]: no shipped font has a bold or slanted face of its own for a label, and the game's
# amounts are not known. FreeType's: a bold outline is 1/24 em wider (half on each side), an italic leans 0.2126.
BOLD_REACH_EM = 1 / 48
ITALIC_SLANT = 0.2126
CUT_MARKS = ("...", chr(0x2026))  # the dots a cut may end in (``linebreak.SBreakRules.ellipsis``)


@dataclass(frozen=True)
class STextRun:
    """A part of the measured text in one look; ``color`` None: the label's own."""

    text: str
    is_bold: bool = False
    is_italic: bool = False
    color: tuple[int, int, int] | None = None


@dataclass(frozen=True)
class SPiece:
    """One run's part of one line: its text, where it starts and ends from the line's left, and for a picture inside
    the text its index (-1: text)."""

    text: str
    x: float
    width: float
    run: STextRun
    picture: int = -1


@dataclass(frozen=True)
class SPlacedLine:
    """A line's box: its left edge in the plane, its top below the text's top and its height (a taller picture
    counted whole: the line's text stands centred in it), and where it starts in the measured text."""

    line: str
    x: float
    y: float
    height: float
    start: int
    text_y: float  # the top of the line's text: half of what a taller picture adds below ``y``


def line_starts(lines: Sequence[str], plain: str) -> list[int]:
    """Where each laid line starts in the measured text: a line is a piece of it, a cut one followed by dots."""
    starts, at = [], 0
    for line in lines:
        kept = line
        found = plain.find(kept, at)
        while found < 0 and kept:  # the dots of an ellipsis are not in the text
            mark = next((mark for mark in CUT_MARKS if kept.endswith(mark)), kept[-1])
            kept = kept[: -len(mark)]
            found = plain.find(kept, at)
        found = max(found, at)
        starts.append(found)
        at = found + len(kept)
    return starts


def placed_lines(
    laid: SLines, plain: str, align: int, width: float, sized: SSized, inline: tuple = ()
) -> list[SPlacedLine]:
    """The lines of ``laid`` placed in a plane of ``width`` by ``align`` (a ``textstyle.EAlign``)."""
    out, y = [], 0.0
    for i, (line, start) in enumerate(zip(laid.lines, line_starts(laid.lines, plain), strict=True)):
        extra = laid.tall[i] if i < len(laid.tall) else 0.0
        free = width - linebreak.line_width(line, sized, inline)  # below 0: past the plane
        x = aligned_offset(free, align)
        out.append(SPlacedLine(line, x, y, laid.first + extra, start, y + extra / 2))
        y += laid.line_height + extra
    return out


def pieces(line: SPlacedLine, runs: Sequence[STextRun], sized: SSized, inline: tuple = ()) -> list[SPiece]:
    """One line cut at its runs' ends and round its pictures, each piece with its place from the line's left."""
    owners = [run for run in runs for _ in run.text]
    if not owners:
        return []
    out, text, first = [], line.line, 0

    def owner_at(i: int) -> STextRun:
        return owners[min(line.start + i, len(owners) - 1)]  # an ellipsis's dots may reach past the text

    def add(end: int, picture: int = -1) -> None:
        nonlocal first
        if end > first:
            part = text[first:end]
            left = linebreak.line_width(text[:end], sized, inline) - linebreak.line_width(part, sized, inline)
            out.append(SPiece(part, left, linebreak.line_width(part, sized, inline), owner_at(first), picture))
        first = end

    for i, char in enumerate(text):
        index = ord(char) - INLINE
        if 0 <= index < INLINE_MAX:
            add(i)
            add(i + 1, index)
        elif i > first and owner_at(i) != owner_at(first):
            add(i)
    add(len(text))
    return out
