"""2070's fonts as its program measures them: a face of the font table at its cell height, from the TrueType file the
game ships, behind the core's text measure (``uicore.interfaces.IMetrics``).

``COldMetrics(files)`` is the entry: ``sized(font, cell, bold)`` a face at a size as the line breaker takes it,
``style_of(font)`` the text style of a font table entry, ``measure`` and ``family`` the two calls of ``IMetrics``.
``CFace(data)`` is one font file. The rules: docs/ui/old-gui-engine.md 1.4, docs/ui/fonts.md "What a size means".
"""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass, field

from ..formats import ttfread
from ..uicore import fontcell, linebreak
from ..uicore.fontcell import whole
from ..uicore.linebreak import SSized
from ..uicore.textstyle import STextStyle
from . import measured
from .files import COldGui, SFont

DECORATED = frozenset(
    {"Outline"}
)  # [I] the flags that make a line 2 px taller (1.4); not Shadow: Headlines' cell is 28
DECORATION_PX = 2.0
BOLD = 600  # a weight from here up is drawn bold
DEFAULT_SIZE = 12.0  # a font without a size: the container's default (fonts.md)
ESTIMATED_EM = 2048 / 2384  # [I] a font with no file: an em as DejaVu Sans Condensed's share of its cell


@dataclass(frozen=True)
class SFaceFile:
    """What the measure takes of a font file, in font units: the cell (``usWinAscent`` + ``usWinDescent``; the
    ``hhea`` ascender and descender where those are 0), the weight class, the advances and the character map."""

    units_per_em: int
    ascent: int
    descent: int
    weight: int
    advances: tuple[int, ...]
    cmap: dict[int, int]
    heights: dict[int, tuple[int, int]] = field(default_factory=dict)  # VDMX: em in pixels -> (top, bottom) pixels


def read_face(data: bytes) -> SFaceFile:
    """A font file's metrics; ``ttfread.CTrueTypeError`` for anything but a TrueType font."""
    font = ttfread.read(data)
    cell = fontcell.read(data)
    advances = tuple(font.advances)
    return SFaceFile(font.units_per_em, cell.ascent, cell.descent, cell.weight, advances, font.cmap, cell.heights)


class CFace:
    """One font file at the sizes asked of it. The program hands the system a font description with the size as the
    cell height (1.4); the em the system takes for it is ``uicore.fontcell.at``. Each glyph's advance is rounded to
    whole pixels [I: a texture font lays glyphs out by their own widths, so no pair kerning]."""

    def __init__(self, face: SFaceFile) -> None:
        self.m_face = face
        self._m_sized: dict[tuple, SSized] = {}

    @classmethod
    def of(cls, data: bytes) -> CFace:
        return cls(read_face(data))

    def at(self, cell_px: float) -> tuple[int, int, int]:
        """The em, the ascent and the line (the system's cell) in pixels for a cell height."""
        return fontcell.at(self.m_face, cell_px)

    def em_px(self, cell_px: float) -> int:
        return self.at(cell_px)[0]

    def sized(self, cell_px: float, is_bold: bool = False, decoration_px: float = 0.0) -> SSized:
        """The face at a cell height: each character's advance, the line (the system's cell at that em, plus
        ``decoration_px``) and the ascent. A bold font whose file is not bold is drawn emboldened, each advance one
        pixel wider [I]. A character the file lacks takes the missing glyph's advance."""
        key = (cell_px, is_bold, decoration_px)
        if key not in self._m_sized:
            face = self.m_face
            em, ascent, line = self.at(cell_px)
            extra = 1 if is_bold and face.weight < BOLD else 0
            widths: dict[str, int] = {}

            def width(char: str) -> int:
                if char not in widths:
                    glyph = face.cmap.get(ord(char), 0)
                    advance = face.advances[glyph] if glyph < len(face.advances) else 0
                    widths[char] = 0 if char in linebreak.UNDRAWN else whole(advance * em / face.units_per_em) + extra
                return widths[char]

            self._m_sized[key] = SSized(lambda text: float(sum(map(width, text))), line + decoration_px, float(ascent))
        return self._m_sized[key]


class COldMetrics:
    """The faces of a game's font table, read from its font files once (any thread). ``scale`` is screen pixels per
    virtual pixel: a ``Relative`` font's cell is its size times it, rounded to whole screen pixels [I]; the sizes it
    answers are in virtual pixels."""

    def __init__(self, files: COldGui | None, scale: float = 1.0) -> None:
        self.m_files, self.m_scale = files, scale
        self._m_faces: dict[str, CFace | None] = {}
        self._m_lock = threading.Lock()

    def font(self, name: str | None) -> SFont | None:
        return self.m_files.fonts.get(name or "") if self.m_files is not None else None

    def by_family(self, family: str) -> SFont | None:
        """The first font of the table whose family starts with ``family`` (a sheet's ``font-family: MagistralTT``)
        and that ships a file."""
        wanted = family.strip().strip("\"'").lower()
        fonts = self.m_files.fonts.values() if self.m_files is not None and wanted else ()
        return next((font for font in fonts if font.file and font.family.lower().startswith(wanted)), None)

    def face(self, file: str) -> CFace | None:
        """A font file's face, None where the game ships none or it cannot be read."""
        with self._m_lock:
            if file not in self._m_faces:
                font = next((f for f in self.m_files.fonts.values() if f.file == file), None) if self.m_files else None
                data = self.m_files.font_file(font) if font is not None and self.m_files is not None else None
                try:
                    self._m_faces[file] = CFace.of(data) if data else None
                except ttfread.CTrueTypeError:
                    self._m_faces[file] = None
            return self._m_faces[file]

    def cell(self, font: SFont | None, size: float | None = None) -> float:
        """A font's cell height in virtual pixels (``size`` overrides the table's, as a sheet's ``font-size`` does)."""
        wanted = size or (font.size if font is not None else DEFAULT_SIZE)
        relative = font is None or "Relative" in font.flags
        return whole(wanted * self.m_scale) / self.m_scale if relative else whole(wanted) / self.m_scale

    def sized(self, font: SFont | None, cell: float, is_bold: bool = False) -> SSized:
        """A face at a cell height in virtual pixels; a font without a file is estimated (``linebreak.estimate``)."""
        face = self.face(font.file) if font is not None and font.file else None
        if face is None:
            return linebreak.estimate(cell * ESTIMATED_EM)
        decoration = DECORATION_PX if font is not None and font.flags & DECORATED else 0.0
        screen = face.sized(cell * self.m_scale, is_bold, decoration)
        scale = self.m_scale
        if scale == 1.0:
            return screen
        return SSized(lambda text: screen.advance(text) / scale, screen.first / scale, screen.ascent / scale)

    def em(self, font: SFont | None, cell: float) -> float:
        """The em a font's glyphs are drawn at for a cell height, in virtual pixels."""
        face = self.face(font.file) if font is not None and font.file else None
        if face is None:
            return cell * ESTIMATED_EM
        return face.em_px(cell * self.m_scale) / self.m_scale

    def style_of(self, font: SFont | None, size: float | None = None, is_bold: bool | None = None) -> STextStyle:
        """The text style a font draws with: its cell as the size, its line as the leading, its weight, its shadow
        and outline where the table sets them."""
        cell = self.cell(font, size)
        bold = is_bold if is_bold is not None else _is_bold(font)
        sized = self.sized(font, cell, bold)
        shadow, outline = _decorations(font)
        return STextStyle(size=cell, is_bold=bold, font=font.name if font else None, leading=sized.first / cell,
                          family=font.family if font is not None else None, shadow=shadow, outline=outline)  # fmt: skip

    def measure(self, text: str, style: STextStyle, width_px: float) -> tuple[float, float]:
        """``IMetrics.measure``: a plain text's size in its style, wrapped at ``width_px`` when that is not 0."""
        sized = self.sized(self.font(style.font), style.size, style.is_bold)
        laid = linebreak.lay_out(text, style, width_px, 0.0, sized, measured.BREAK_RULES)
        return laid.width_px, laid.height_px

    def family(self, font: str | None, language: str) -> tuple[str | None, float]:
        """``IMetrics.family``: the family a font table entry names (one list for every language, fonts.md)."""
        found = self.font(font)
        return (found.family or None, 1.0) if found is not None else (None, 1.0)


def _is_bold(font: SFont | None) -> bool:
    """[I] The weight counts where the entry's flags name ``Weight``; a family named bold is its file's own weight."""
    return font is not None and "Weight" in font.flags and font.weight >= BOLD


def _argb(value: int) -> tuple[tuple[int, int, int], float]:
    return ((value >> 16) & 255, (value >> 8) & 255, value & 255), ((value >> 24) & 255) / 255.0


def _decorations(font: SFont | None) -> tuple[tuple | None, tuple | None]:
    """The shadow (colour, alpha, distance, angle) and outline (colour, alpha) of a font, only where the table sets
    their fields: their defaults are not read (old-gui-engine.md 1.4), so a flag alone draws neither."""
    shadow = outline = None
    if font is not None and font.shadow_offset is not None and font.shadow_color is not None:
        (x, y), (rgb, alpha) = font.shadow_offset, _argb(font.shadow_color)
        shadow = (rgb, alpha, (x * x + y * y) ** 0.5, _degrees(x, y))
    if font is not None and font.outline_color is not None:
        outline = _argb(font.outline_color)
    return shadow, outline


def _degrees(x: float, y: float) -> float:
    return math.degrees(math.atan2(y, x))
