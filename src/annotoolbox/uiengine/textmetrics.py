"""Text measured as the game measures it: from the glyph data its text shader draws (the Slug font data), its markup
read before the line breaker (``uicore.linebreak``) lays it out.

``CGlyphFace`` measures from one glyph data file (``glyphfaces.face`` finds a style's, read once; None for a font
without glyph data, which the caller measures from the font file instead); ``lay_out(text, style, width_px, height_px,
sized)`` gives the lines and their size. docs/ui/phoenix-engine.md section 3.3 is the plan, docs/ui/117/layout.md
"Labels" the rules, docs/formats/slug-font-format.md the glyph data.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..formats import leb128, phoenixedit, phoenixfields, slugread
from ..uicore import linebreak
from ..uicore.linebreak import SLines, SSized
from ..uicore.textstyle import STextStyle
from . import gamelanguages, textmarkup
from .measured import textrules

GLYPH_DATA = "dd9db274"  # the font data asset's field with the glyph data (slug-font-format "Where it sits")
RUNS_KEPT = 50_000  # measured runs a face keeps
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
    font, data = phoenixfields.get(localized, "DefaultFont"), phoenixfields.get(localized, "FontDescriptor")
    scale = float(phoenixfields.get(localized, "ScalingFactor", 1.0) or 1.0)
    for exception in phoenixedit.objects(localized, "LanguagesExceptions"):
        if gamelanguages.same(language, str(phoenixfields.get(exception, "Language", ""))):  # "Simplified Chinese"
            font = phoenixfields.get(exception, "FontException") or font
            data = phoenixfields.get(exception, "FontDescriptor")  # an exception without data draws from its font file
            scale = float(phoenixfields.get(exception, "ScalingFactor", scale) or scale)
    return SFontRef(font or None, data or None, scale)


def glyph_file(files, key: str | None) -> slugread.SSlugFile | None:
    """The glyph data a font data asset holds, without its textures' values (a drawing reads them later,
    ``slugread.with_textures``); None for none or one that does not read (the ``GFOF`` blob kind)."""
    asset = files.root(key) if key else None
    raw = phoenixfields.get(asset, GLYPH_DATA) if asset is not None else None
    if not isinstance(raw, bytes | bytearray) or not raw:
        return None
    try:
        length, start = leb128.decode(bytes(raw))
        return slugread.read(bytes(raw[start : start + length]), has_textures=False)
    except (slugread.CSlugError, IndexError):
        return None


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
            if number == 0 and textrules.is_drawn_as_space(char):
                number = slugread.glyph_of(self.m_font, ord(" "))
            self._m_glyphs[char] = number
        return self._m_glyphs[char]

    def glyphs(self, text: str, is_tabular: bool = False, has_ligatures: bool = True) -> list[int]:
        """The glyphs a run draws: a soft hyphen and the zero-width marks left out (``UNDRAWN``), standard ligatures
        joined (``has_ligatures``, the style's ``StandardLigatures``) and figures in their tabular form
        (``is_tabular``, its ``NumbersStyle``)."""
        undrawn = textrules.undrawn()
        numbers = [self.glyph(char) for char in text if char not in undrawn]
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


def measured_text(text: str, style) -> str:
    """What is measured of a label's text: with ``Html`` on its markup read, an inline picture one character."""
    text = text.replace("\r\n", "\n")  # the game's texts end some lines in both
    return textmarkup.parse(text).plain if getattr(style, "is_html", False) else text


def lay_out(text: str, style: STextStyle, width_px: float, height_px: float, sized: SSized) -> SLines:
    """``measured_text`` broken and cut as the label's overflow modes say, by 117's rules (``textrules.break_rules``)."""
    return linebreak.lay_out(
        measured_text(text, style), style, width_px, height_px, sized, textrules.break_rules()
    )  # fmt: skip
