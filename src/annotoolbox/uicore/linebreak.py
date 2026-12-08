"""A text broken into lines and cut as its overflow modes say, over any face that gives a run's advance.

``lay_out(text, style, width_px, height_px, sized, rules)`` is the entry, over a text whose markup the engine has
already read (a picture inside it is one stand-in character from ``INLINE``); ``sized`` is the face at its size
(``estimate`` for a text no font answers), ``rules`` how the engine breaks and cuts (``SBreakRules``: each engine's
own). ``split_word`` and ``cut_line`` are its two cuts, for an engine that breaks its own lines.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from .textstyle import DEFAULT_LEADING, EAlign, STextStyle

ESTIMATE_EM = 0.5  # [I] a character's advance where no font answers, as the context's own estimate
SOFT_HYPHEN = chr(0x00AD)
ZERO_WIDTH_SPACE = chr(0x200B)  # the CJK texts' break points between words: no room, no glyph
# no glyph and no room: the soft hyphen, and the zero-width marks (the space, the joiners, the word joiner)
UNDRAWN = frozenset((SOFT_HYPHEN, ZERO_WIDTH_SPACE, chr(0x200C), chr(0x200D), chr(0x2060), chr(0xFEFF)))
BREAKS = re.compile(f"( |{ZERO_WIDTH_SPACE})")  # where a line may break: a blank, or a zero-width space
INLINE = 0xE000  # inline picture i is the character U+E000 + i in the text to be laid out
INLINE_MAX = 0x1000


@dataclass(frozen=True)
class SSized:
    """A face at one size, in the label's own units: a run's advance, the first line's height and the ascent."""

    advance: Callable[[str], float]
    first: float
    ascent: float


@dataclass(frozen=True)
class SBreakRules:
    """How a text engine breaks, cuts and counts: no default, since every engine reads or measures its own."""

    ellipsis: str  # what an ellipsis cut puts after the characters kept
    does_split_long_words: bool  # a word wider than the plane is broken inside
    has_trailing_blank_room: bool  # a wrapped line's trailing blanks take room
    has_leading_blank_room: bool  # a paragraph's leading blanks take room
    does_clip_report_plane: bool  # a clipped text is as wide as its plane
    does_keep_whole_lines: bool  # a vertical overflow mode keeps whole lines only
    is_first_line_font_height: bool  # the first line is the font's height, else a line step
    does_picture_count_whole: bool  # an inline picture taller than the line adds its excess


def estimate(size: float) -> SSized:
    """A face for a text no font answers: every character ``ESTIMATE_EM`` wide, a line 1.25 sizes high [I]."""
    return SSized(lambda text: sum(char not in UNDRAWN for char in text) * ESTIMATE_EM * size, 1.25 * size, size)


@dataclass
class SLines:
    """A text broken into lines, and the size the lines take."""

    lines: list[str]
    width_px: float  # the widest line
    height_px: float  # the first line's height, then a step for each further line
    line_height: float  # the step from one line to the next: the style's leading times its size
    first: float = 0.0  # the first line's height: the font's own (ascent plus descent)
    rise: float = 0.0  # how far the first line starts above the plane: half a taller inline picture's excess
    tall: tuple[float, ...] = ()  # per line, what an inline picture adds to its height


class _CMeasure:
    """A line's width over a sized face, inline pictures (stand-in characters from ``INLINE``) at their own widths."""

    def __init__(self, sized: SSized, inline: tuple[tuple[float, float] | None, ...]) -> None:
        self.m_sized, self.m_inline = sized, inline

    def size_of(self, char: str) -> tuple[float, float] | None:
        index = ord(char) - INLINE
        if not 0 <= index < INLINE_MAX:
            return None
        known = self.m_inline[index] if index < len(self.m_inline) else None
        return known or (self.m_sized.first, self.m_sized.first)  # [I] a picture of unknown size: the line's square

    def width(self, line: str) -> float:
        total, run = 0.0, ""
        for char in line:
            picture = self.size_of(char)
            if picture is None:
                run += char
                continue
            total += (self.m_sized.advance(run) if run else 0.0) + picture[0]
            run = ""
        return total + (self.m_sized.advance(run) if run else 0.0)

    def excess(self, line: str) -> float:
        """What the tallest inline picture of a line adds to its height: it is centred on the line and counts whole
        (layout.md "Fonts, as the game measures them"; the step of a later line [I])."""
        heights = [picture[1] for picture in map(self.size_of, line) if picture is not None]
        return max(0.0, max(heights, default=0.0) - self.m_sized.first)


def line_width(line: str, sized: SSized, inline: tuple[tuple[float, float] | None, ...] = ()) -> float:
    """A line's width as ``lay_out`` measures it, its pictures (stand-in characters) at their own widths."""
    return _CMeasure(sized, tuple(inline)).width(line)


def _wrap(text: str, measure: _CMeasure, width_px: float, rules: SBreakRules) -> list[str]:
    """``text`` in lines no wider than ``width_px``: broken at blanks and zero-width spaces (``BREAKS``: the CJK texts
    mark their words with them), and a word wider than the plane inside the word where the rules say so."""
    out = []
    for para in text.split("\n"):
        line, gap, first = "", "", len(out)
        parts = BREAKS.split(para)  # word, break, word, break ... word
        for i in range(0, len(parts), 2):
            word = parts[i]
            # a paragraph's leading blanks, as the rules count them; those after a break never
            trial = f"{line}{gap}{word}" if line or len(out) == first else word
            if not line and len(out) == first and not rules.has_leading_blank_room:
                trial = trial.lstrip(" ")
            if line and measure.width(_shown(trial, rules)) > width_px:
                out.append(line)
                trial = word
            *full, line = split_word(trial, measure.width, width_px, rules) if rules.does_split_long_words else [trial]
            out += full
            gap = parts[i + 1] if i + 1 < len(parts) else ""
        out.append(line)
    return [_shown(line, rules) for line in out]


def _shown(line: str, rules: SBreakRules) -> str:
    return line if rules.has_trailing_blank_room else line.rstrip(" ")


def _fitting(fits: Callable[[int], bool], longest: int) -> int:
    """The largest n up to ``longest`` with ``fits(n)``, else 0, ``fits`` never true again past a False (advances are
    not negative). Doubling from the start keeps what is measured in the size of the answer, not of the text."""
    low, step = 0, 1
    while low + step <= longest and fits(low + step):
        low += step
        step *= 2
    high = min(low + step, longest + 1)  # the first length known not to fit, or past the end
    while high - low > 1:
        middle = (low + high) // 2
        if fits(middle):
            low = middle
        else:
            high = middle
    return low


def split_word(word: str, advance: Callable[[str], float], width_px: float, rules: SBreakRules) -> list[str]:
    """A word as the pieces that fit ``width_px``, one character at least in each, its trailing blanks as the rules
    count them."""
    out, start, shown_end = [], 0, len(_shown(word, rules))
    while len(word) - start > 1:
        rest = len(word) - start
        count = _fitting(lambda n, at=start: advance(word[at : at + n]) <= width_px, rest)
        if shown_end - start <= count:  # what is left fits, its trailing blanks taking no room
            break
        cut = max(1, min(count, rest - 1))
        out.append(word[start : start + cut])
        start += cut
    return [*out, word[start:]]


def cut_line(
    line: str, advance: Callable[[str], float], width_px: float, has_ellipsis: bool, rules: SBreakRules,
    is_forced: bool = False,
) -> str:  # fmt: skip
    """A line cut to whole characters inside ``width_px``; with ``has_ellipsis`` the rules' dots follow the cut, its
    trailing blanks dropped, and stand alone where no character fits before them. ``is_forced``: the dots follow a
    line that fits too."""
    if not is_forced and advance(line) <= width_px:
        return line
    if not has_ellipsis:
        return line[: max(1, _fitting(lambda n: advance(line[:n]) <= width_px, len(line)))]
    count = _fitting(lambda n: advance(line[:n].rstrip() + rules.ellipsis) <= width_px, len(line))
    return line[:count].rstrip() + rules.ellipsis


def _is_clipped(style: STextStyle) -> bool:
    """A text cut at the plane's edge (``ClipPixel``, ``ClipCharacter``): its shown width is the plane's where it is
    wider; a justified text of several lines is as wide as the plane too (layout.md "The text probe")."""
    return style.is_clipping and style.cut != "ellipsis"


def lay_out(
    text: str, style: STextStyle, width_px: float, height_px: float, sized: SSized, rules: SBreakRules
) -> SLines:  # fmt: skip
    """``text`` broken and cut as the style's overflow modes say inside a plane of ``width_px`` (and ``height_px``),
    by the engine's ``rules``; the text's markup is already read, ``sized`` is its face at its size."""
    measure = _CMeasure(sized, tuple(style.inline))
    line_height = style.size * (style.leading or DEFAULT_LEADING)
    first = sized.first if rules.is_first_line_font_height else line_height
    lines = _wrap(text, measure, width_px, rules) if style.is_wrapping and width_px > 0 else text.split("\n")
    is_wider = width_px > 0 and any(measure.width(line) > width_px for line in lines)
    if width_px > 0 and style.cut in ("character", "ellipsis"):
        lines = [cut_line(line, measure.width, width_px, style.cut == "ellipsis", rules) for line in lines]
    tall = [measure.excess(line) if rules.does_picture_count_whole else 0.0 for line in lines]
    if height_px > 0 and style.vcut and rules.does_keep_whole_lines:
        keep = 1
        while keep < len(lines) and first + keep * line_height + sum(tall[: keep + 1]) <= height_px + 0.5:
            keep += 1
        if keep < len(lines):
            lines, tall = lines[:keep], tall[:keep]
            if style.vcut == "ellipsis":
                lines[-1] = cut_line(lines[-1], measure.width, width_px or 1e9, True, rules, is_forced=True)
    widest = max((measure.width(line) for line in lines), default=0.0)
    is_justified = style.align == EAlign.JUSTIFY and style.is_wrapping and len(lines) > 1
    if (is_wider and rules.does_clip_report_plane and _is_clipped(style)) or (width_px > 0 and is_justified):
        widest = width_px
    height = first + line_height * max(0, len(lines) - 1) + sum(tall)
    return SLines(lines, widest, height, line_height, first, tall[0] / 2 if tall else 0.0, tuple(tall))
