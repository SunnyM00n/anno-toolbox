"""The game's own fonts for the preview, and the preview's text metrics: a text style's localized font measured from
its glyph data where the font has one (``uiengine.textmetrics``), else followed to its font file (``data/fonts/...``)
and loaded into Qt; lines broken and cut by the core's rules (``textmetrics.lay_out``).

``CFontMetrics(files)`` is the preview's ``IMetrics``; ``CGameFonts(files)`` resolves a localized font to a Qt family
(``family``); ``lay_out(text, style, width)`` gives the lines and their size. docs/ui/fonts.md is the font chain,
docs/ui/117/layout.md "Labels" the overflow modes, docs/ui/phoenix-engine.md section 3.3 the glyph data.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QFont, QFontMetricsF

from ..formats import phoenixfields
from ..suite.widgets.gamefonts import CFontRegistry
from ..uicore.linebreak import SLines, SSized
from ..uicore.textstyle import STextStyle
from ..uiengine import textmetrics

FALLBACK = "Georgia"  # a system serif where the game's font cannot be read


@dataclass(frozen=True)
class SFontFace:
    family: str
    scale: float = 1.0  # the localized font's ScalingFactor
    is_loaded: bool = False  # the game's own outlines, not a stand-in


class CGameFonts:
    """The localized fonts of a game's UI files, loaded on first use; ``family(guid, language)`` is the entry."""

    def __init__(self, files) -> None:
        self.m_files = files
        self.m_registry = CFontRegistry(files.m_tree.read)
        self._m_faces: dict[tuple[str, str], SFontFace] = {}

    def _load(self, path: str) -> str | None:
        """The family of a font file of the game, loaded once; None when it cannot be read."""
        return self.m_registry.face(path).family

    def notes(self) -> list[str]:
        """Why a font is drawn in a stand-in, one line each (for the Checks list)."""
        return self.m_registry.notes()

    def family(self, guid: str | None, language: str = "english") -> SFontFace:
        """The face a localized font (a ``LocalizedFont`` GUID) draws with in ``language``."""
        key = (guid or "", language)
        if key not in self._m_faces:
            self._m_faces[key] = self._resolve(guid, language)
        return self._m_faces[key]

    def lookup(self, guid: str | None, language: str = "english") -> tuple[str | None, float]:
        """(family, scale) for ``layout.Context.fonts``; the family is None where the game's font is not read."""
        face = self.family(guid, language)
        return (face.family if face.is_loaded else None), face.scale

    def stand_in(self) -> SFontFace:
        """The first font file of the game's font assets that loads: drawn where a style's font cannot be read
        (a system font may be missing, offscreen above all)."""
        if ("", "*") not in self._m_faces:
            family = None
            for entry in self.m_files.of_kind("FT"):
                font_asset = self.m_files.root(entry.key)
                path = phoenixfields.get(font_asset, "FontId") if font_asset is not None else None
                family = self._load(path) if path else None
                if family:
                    break
            self._m_faces[("", "*")] = SFontFace(family or FALLBACK, 1.0, family is not None)
        return self._m_faces[("", "*")]

    def _resolve(self, guid: str | None, language: str) -> SFontFace:
        ref = textmetrics.resolve(self.m_files, guid, language)
        if ref is None:
            return self.stand_in()
        font_asset = self.m_files.root(ref.font) if ref.font else None
        path = phoenixfields.get(font_asset, "FontId") if font_asset is not None else None
        family = self._load(path) if path else None
        return SFontFace(family, ref.scale, True) if family else self.stand_in()


class CFontMetrics:
    """The preview's text metrics (``uicore.interfaces.IMetrics``): the glyph data where a style's font has it
    (``STextStyle.face``), else the font file through Qt."""

    def __init__(self, files) -> None:
        self.m_fonts = CGameFonts(files)

    def measure(self, text: str, style: STextStyle, width_px: float) -> tuple[float, float]:
        """The size a text takes in its font: one line, or wrapped at ``width_px``; a wrapped text is as wide as its
        widest line (the game's DisplayedSize)."""
        lines = lay_out(text or " ", style, width_px, style.plane[1])  # the plane's height: the vertical cut
        return lines.width_px, lines.height_px

    def family(self, font: str | None, language: str) -> tuple[str | None, float]:
        return self.m_fonts.lookup(font, language)

    def notes(self) -> list[str]:
        return self.m_fonts.notes()


def qfont(style: STextStyle) -> QFont:
    """The Qt font of a style: its family (the game's, else a stand-in), pixel size, weight and slant. The game's
    ``LetterSpacing`` (0 to 25) widens no text by a measurable amount (layout.md "Fonts"), so it is left out."""
    font = QFont(style.family or FALLBACK)
    font.setStyleHint(QFont.StyleHint.Serif)
    font.setPixelSize(max(1, round(style.size)))
    font.setBold(style.is_bold)
    font.setItalic(style.is_italic)
    return font


def sized(style: STextStyle) -> SSized:
    """The face that measures a style at its size: its glyph data, else its font file through Qt."""
    if style.face is not None:
        return style.face.sized(style.size, style.numbers_style in textmetrics.TABULAR, style.has_standard_ligatures)
    metrics = QFontMetricsF(qfont(style))
    return SSized(metrics.horizontalAdvance, metrics.height(), metrics.ascent())


def lay_out(text: str, style: STextStyle, width_px: float, height_px: float = 0.0) -> SLines:
    """``text`` broken and cut as the label's overflow modes say inside a plane of ``width_px`` (and ``height_px``)."""
    return textmetrics.lay_out(text, style, width_px, height_px, sized(style))
