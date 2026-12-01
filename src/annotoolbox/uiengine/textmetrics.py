"""Text measured as the game measures it: from the glyph data its text shader draws (the Slug font data), and a label's
text broken into lines as its overflow modes say, over any face that gives a text's advance.

``CGlyphFace`` measures from one glyph data file (``glyphfaces.face`` finds a style's, read once; None for a font
without glyph data, which the caller measures from the font file instead); ``lay_out(text, style, width_px, height_px,
sized)`` gives the lines and their size. docs/ui/phoenix-engine.md section 3.3 is the plan, docs/ui/117/layout.md
"Labels" the rules, docs/formats/slug-font-format.md the glyph data.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from ..formats import leb128, phoenixedit, slugread
from . import fields, gamelanguages, textmarkup

ELLIPSIS = "..."  # three full stops, not the one character (the probe's widths, layout.md "The text probe")
GLYPH_DATA = "dd9db274"  # the font data asset's field with the glyph data (slug-font-format "Where it sits")
ESTIMATE_EM = 0.5  # [I] a character's advance where no font answers, as the context's own estimate
RUNS_KEPT = 50_000  # measured runs a face keeps
SOFT_HYPHEN = chr(0x00AD)  # takes no room where the line does not break at it (5 of 5 labels; a break there is [I])
TABULAR = (3, 4)  # NumbersStyle TabularLining, TabularOldStyle: the figures' tabular forms (the old style [I])


@dataclass(frozen=True)
class SFontRef:
    """What a localized font draws with in one language: the font asset (its ``FontId`` names the font file), the
    font data asset with the glyph data (None: drawn from the font file) and the size factor."""

    font: str | None
    data: str | None
    scale: float = 1.0


def resolve(files, guid: str | None, language: str) -> SFontRef | None:
    """The font a localized font (a ``LocalizedFont`` GUID) draws with in ``language``: its default font and data, or
    those of the language's exception; None when ``guid`` is no localized font of ``files``."""
    localized = files.root(guid) if guid else None
    if localized is None:
        return None
    font, data = fields.get(localized, "DefaultFont"), fields.get(localized, "FontDescriptor")
    scale = float(fields.get(localized, "ScalingFactor", 1.0) or 1.0)
    for exception in phoenixedit.objects(localized, "LanguagesExceptions"):
        if gamelanguages.same(language, str(fields.get(exception, "Language", ""))):  # "Simplified Chinese"
            font = fields.get(exception, "FontException") or font
            data = fields.get(exception, "FontDescriptor")  # an exception without data draws from its font file
            scale = float(fields.get(exception, "ScalingFactor", scale) or scale)
    return SFontRef(font or None, data or None, scale)


def glyph_file(files, key: str | None) -> slugread.SSlugFile | None:
    """The glyph data a font data asset holds, without its textures' values (a drawing reads them later,
    ``slugread.with_textures``); None for none or one that does not read (the ``GFOF`` blob kind)."""
    asset = files.root(key) if key else None
    raw = fields.get(asset, GLYPH_DATA) if asset is not None else None
    if not isinstance(raw, bytes | bytearray) or not raw:
        return None
    try:
        length, start = leb128.decode(raw)
        return slugread.read(bytes(raw[start : start + length]), textures=False)
    except (slugread.CSlugError, IndexError):
        return None


@dataclass(frozen=True)
class SSized:
    """A face at one size, in the label's own units: a run's advance, the first line's height and the ascent."""

    advance: Callable[[str], float]
    first: float
    ascent: float


class CGlyphFace:
    """The glyph data of one font: each code point's advance with the kerning of the glyph before it (em), the
    standard ligatures and the tabular figures, and the line metrics (``MTRC``: ascent and descent)."""

    def __init__(self, font: slugread.SSlugFile) -> None:
        self.m_font = font
        ascent, descent = (font.floats("MTRC") + (0.0, 0.0))[:2]
        self.m_ascent, self.m_height = ascent, ascent - descent  # a line's own height (layout.md "Fonts")
        self._m_glyphs: dict[str, int] = {}
        self._m_advances: dict[int, float] = {}
        self._m_kerning: dict[int, dict[int, float]] = {}
        self._m_ligatures: dict[int, tuple[slugread.SLigature, ...]] = {}
        self._m_runs: dict[tuple[str, bool, bool], float] = {}

    def glyph(self, char: str) -> int:
        """The glyph number of a character: a space the font lacks is its space; 0, the missing glyph, for anything
        else it lacks [I]: the fallback fonts are not followed (layout.md "The glyph data's measure")."""
        if char not in self._m_glyphs:
            number = slugread.glyph_of(self.m_font, ord(char))
            if number == 0 and unicodedata.category(char) == "Zs":  # U+00A0 in 50 of 50 labels; the others [I]
                number = slugread.glyph_of(self.m_font, ord(" "))
            self._m_glyphs[char] = number
        return self._m_glyphs[char]

    def glyphs(self, text: str, is_tabular: bool = False, has_ligatures: bool = True) -> list[int]:
        """The glyphs a run draws: a soft hyphen left out, standard ligatures joined (``has_ligatures``, the style's
        ``StandardLigatures``) and figures in their tabular form (``is_tabular``, its ``NumbersStyle``)."""
        numbers = [self.glyph(char) for char in text if char != SOFT_HYPHEN]
        if has_ligatures:
            numbers = self._joined(numbers)
        if is_tabular:
            numbers = [slugread.substitutions(self.m_font, n).get(slugread.TABULAR_FIGURES, n) for n in numbers]
        return numbers

    def _joined(self, numbers: list[int]) -> list[int]:
        out, i = [], 0
        while i < len(numbers):
            if numbers[i] not in self._m_ligatures:
                self._m_ligatures[numbers[i]] = slugread.ligatures(self.m_font, numbers[i])
            found = next((ligature for ligature in self._m_ligatures[numbers[i]]
                          if ligature.feature == slugread.STANDARD_LIGATURES
                          and tuple(numbers[i + 1 : i + 1 + len(ligature.following)]) == ligature.following), None)  # fmt: skip
            out.append(found.glyph if found else numbers[i])
            i += 1 + (len(found.following) if found else 0)
        return out

    def glyph_advance(self, number: int) -> float:
        """One glyph's advance in em (0 for a glyph past the records)."""
        if number not in self._m_advances:
            try:
                self._m_advances[number] = slugread.record(self.m_font, number).advance
            except slugread.CSlugError:  # a glyph index past the records: a damaged file draws nothing there
                self._m_advances[number] = 0.0
        return self._m_advances[number]

    def kerning(self, before: int, number: int) -> float:
        """What the pair (``before``, ``number``) moves ``number`` by, in em (the glyph data's kerning table)."""
        if number not in self._m_kerning:
            self._m_kerning[number] = slugread.kerning(self.m_font, number)
        return self._m_kerning[number].get(before, 0.0)

    def advance_em(self, text: str, is_tabular: bool = False, has_ligatures: bool = True) -> float:
        """A run's advance in em: its ``glyphs``' advances and the kerning between neighbours."""
        key = (text, is_tabular, has_ligatures)
        known = self._m_runs.get(key)
        if known is not None:
            return known
        total, before = 0.0, -1
        for number in self.glyphs(text, is_tabular, has_ligatures):
            total += self.glyph_advance(number) + (self.kerning(before, number) if before >= 0 else 0.0)
            before = number
        if len(self._m_runs) > RUNS_KEPT:  # a wrap tries many runs; the cache starts over rather than grow
            self._m_runs.clear()
        self._m_runs[key] = total
        return total

    def sized(self, size: float, is_tabular: bool = False, has_ligatures: bool = True) -> SSized:
        return SSized(
            lambda text: self.advance_em(text, is_tabular, has_ligatures) * size,
            self.m_height * size,
            self.m_ascent * size,
        )


def estimate(size: float) -> SSized:
    """A face for a text no font answers: every character ``ESTIMATE_EM`` wide, a line 1.25 sizes high [I]."""
    return SSized(lambda text: len(text) * ESTIMATE_EM * size, 1.25 * size, size)


@dataclass
class SLines:
    lines: list[str]
    width_px: float  # the widest line
    height_px: float  # the first line's height, then a step for each further line
    line_height: float  # the step from one line to the next: the style's leading times its size
    first: float = 0.0  # the first line's height: the font's own (ascent plus descent)
    rise: float = 0.0  # how far the first line starts above the plane: half a taller inline picture's excess
    tall: tuple[float, ...] = ()  # per line, what an inline picture adds to its height


class _CMeasure:
    """A line's width over a sized face, inline pictures (stand-in characters from U+E000) at their own widths."""

    def __init__(self, sized: SSized, inline: tuple[tuple[float, float] | None, ...]) -> None:
        self.m_sized, self.m_inline = sized, inline

    def size_of(self, char: str) -> tuple[float, float] | None:
        index = ord(char) - textmarkup.INLINE
        if not 0 <= index < textmarkup.INLINE_MAX:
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


def _wrap(text: str, measure: _CMeasure, width_px: float) -> list[str]:
    """``text`` in lines no wider than ``width_px``: broken at blanks, and a word wider than the plane inside the word
    (the game breaks it too: layout.md "The text probe"); a line's trailing blanks take no room."""
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = f"{line} {word}" if line else word
            if line and measure.width(trial.rstrip(" ")) > width_px:
                out.append(line)
                trial = word
            *full, line = _pieces(trial, measure, width_px)
            out += full
        out.append(line)
    return [line.rstrip(" ") for line in out]


def _pieces(word: str, measure: _CMeasure, width_px: float) -> list[str]:
    """A word as the pieces that fit ``width_px``, one character at least in each."""
    out = []
    while len(word) > 1 and measure.width(word.rstrip(" ")) > width_px:
        cut = len(word) - 1
        while cut > 1 and measure.width(word[:cut]) > width_px:
            cut -= 1
        out.append(word[:cut])
        word = word[cut:]
    return [*out, word]


def _cut(line: str, measure: _CMeasure, width_px: float, ellipsis: bool, is_forced: bool = False) -> str:
    """A line cut to whole characters inside ``width_px``; with ``ellipsis`` the dots follow the cut, its trailing
    blanks dropped (the probe: "Travellers arrive..." is 127.87 wide, layout.md "The text probe"). ``is_forced``:
    the dots follow a line that fits too (the last line a vertical ellipsis keeps)."""
    if not is_forced and measure.width(line) <= width_px:
        return line
    if not ellipsis:
        while len(line) > 1 and measure.width(line) > width_px:
            line = line[:-1]
        return line
    while line and measure.width(line.rstrip() + ELLIPSIS) > width_px:
        line = line[:-1]
    return line.rstrip() + ELLIPSIS


def _is_clipped(style) -> bool:
    """A text cut at the plane's edge (``ClipPixel``, ``ClipCharacter``): its shown width is the plane's where it is
    wider; a justified text of several lines is as wide as the plane too (layout.md "The text probe")."""
    return style.clip and style.cut != "ellipsis"


def measured_text(text: str, style) -> str:
    """What is measured of a label's text: with ``Html`` on its markup read, an inline picture one character."""
    text = text.replace("\r\n", "\n")  # the game's texts end some lines in both
    return textmarkup.parse(text).plain if getattr(style, "html", False) else text


def lay_out(text: str, style, width_px: float, height_px: float, sized: SSized) -> SLines:
    """``text`` broken and cut as the label's overflow modes say inside a plane of ``width_px`` (and ``height_px``);
    ``style`` is the label's ``labels.STextStyle``, ``sized`` its face at its size."""
    measure = _CMeasure(sized, tuple(getattr(style, "inline", ())))
    text = measured_text(text, style)
    first = sized.first  # the game: the font's own height, then leading x size a line (layout.md "Fonts")
    line_height = style.size * (style.leading or 1.2)
    lines = _wrap(text, measure, width_px) if style.wrap and width_px > 0 else text.split("\n")
    is_wider = width_px > 0 and any(measure.width(line) > width_px for line in lines)
    if width_px > 0 and style.cut in ("character", "ellipsis"):
        lines = [_cut(line, measure, width_px, style.cut == "ellipsis") for line in lines]
    tall = [measure.excess(line) for line in lines]
    if height_px > 0 and style.vcut:
        keep = 1
        while keep < len(lines) and first + keep * line_height + sum(tall[: keep + 1]) <= height_px + 0.5:
            keep += 1
        if keep < len(lines):
            lines, tall = lines[:keep], tall[:keep]
            if style.vcut == "ellipsis":
                lines[-1] = _cut(lines[-1], measure, width_px or 1e9, True, is_forced=True)
    widest = max((measure.width(line) for line in lines), default=0.0)
    if (is_wider and _is_clipped(style)) or (width_px > 0 and style.align == 3 and style.wrap and len(lines) > 1):
        widest = width_px
    height = first + line_height * max(0, len(lines) - 1) + sum(tall)
    return SLines(lines, widest, height, line_height, first, tall[0] / 2 if tall else 0.0, tuple(tall))
