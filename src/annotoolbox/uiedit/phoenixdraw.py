"""What the drawing backends ask of the Phoenix engine: ``DRAWING``, its ``uicore.interfaces.SDrawing``.

The effects are ``uiengine.effects`` itself; the text layout is the preview's fonts and a label's vertical alignment,
the glyph path draws a font's curves (``uiengine.glyphcover``) and the scene effects are ``worldfx``'s. Hand
``DRAWING`` to ``canvas.draw``, the backends and ``previewdraw``'s requests.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtGui import QFont

from ..uicore import textruns
from ..uicore.drawlist import SDrawItem
from ..uicore.interfaces import SDrawing
from ..uicore.linebreak import SLines
from ..uicore.picturedecode import SPicture
from ..uicore.textstyle import STextStyle
from ..uicore.worldscene import CScene
from ..uiengine import effects, glyphcover, phoenixsource, textmetrics
from ..uiengine.measured import textrules
from ..uiengine.world import worldfx
from ..uimodel import sources
from ..uimodel.sources import SUiSource
from . import fonts


class _CText:
    """A label's text as the preview lays it out (``uicore.interfaces.ITextLayout``)."""

    def lay_out(self, text: str, style: STextStyle, width_px: float, height_px: float = 0.0) -> SLines:
        return fonts.lay_out(text, style, width_px, height_px)

    def top(self, style: STextStyle, height_px: float, laid: SLines, ascent: float) -> float:
        return textrules.text_top(style.valign, height_px, laid.height_px, ascent, laid.first, laid.rise)

    def font(self, style: STextStyle) -> QFont:
        return fonts.qfont(style)


class _CGlyphText:
    """Text from the glyph curves of a style's font (``uicore.interfaces.IGlyphText``)."""

    def face(self, style: STextStyle) -> glyphcover.CGlyphFace | None:
        return style.face if isinstance(style.face, glyphcover.CGlyphFace) else None

    def runs(self, face: glyphcover.CGlyphFace, style: STextStyle, laid: SLines, plane: tuple[float, float],
             scale: tuple[float, float], shift: tuple[float, float]) -> list[glyphcover.SRun]:  # fmt: skip
        """The laid lines' coverage on the grid of device pixels: aligned in the plane by the advances the measure
        takes (kerning, ligatures, tabular figures), the first baseline the glyph data's ascent below the text's top
        (the line breaks are the layout's, ``fonts.lay_out``); each run of the text in its own look."""
        width, height = plane
        ascent = face.m_ascent * style.size
        top = textrules.text_top(style.valign, height, laid.height_px, ascent, laid.first, laid.rise)
        pixels_per_em = (style.size * scale[0], style.size * scale[1])
        is_tabular, has_ligatures = style.numbers_style in textmetrics.TABULAR, style.has_standard_ligatures
        sized = face.sized(style.size, is_tabular, has_ligatures)
        plain = "".join(part.text for part in style.runs)
        out = []
        for line in textruns.placed_lines(laid, plain, style.align, width, sized, style.inline):
            whole = textruns.SPiece(line.line, 0.0, 0.0, textruns.STextRun(line.line))
            for piece in textruns.pieces(line, style.runs, sized, style.inline) if style.runs else [whole]:
                if piece.picture >= 0:
                    continue  # the pictures are widgets the layout placed (``labels.picture_items``)
                baseline = top + line.text_y + ascent
                origin = ((line.x + piece.x) * scale[0] + shift[0], baseline * scale[1] + shift[1])
                slant = textruns.ITALIC_SLANT if style.is_italic or piece.run.is_italic else 0.0
                # bold widens nothing the measure takes: the same places, a wider outline
                widen = textruns.BOLD_REACH_EM if style.is_bold or piece.run.is_bold else 0.0
                found = glyphcover.run(face, piece.text, pixels_per_em, origin, is_tabular, has_ligatures, slant, widen)
                if found is not None:
                    out.append(replace(found, color=piece.run.color))
        return out

    def dilate(self, found: glyphcover.SRun, radius_px: float) -> glyphcover.SRun:
        return glyphcover.dilate(found, radius_px)


class _CWorld:
    """The effects that read the 3D scene (``uicore.interfaces.IWorldShade``)."""

    def reads_scene(self, fx: dict) -> bool:
        return any(name in fx for name in effects.WORLD)

    def is_hidden_without_scene(self, fx: dict) -> bool:
        return "background_blur" in fx

    def shade(self, item: SDrawItem, picture: SPicture | None, scene: CScene,
              frame: tuple[float, float]) -> tuple[SDrawItem, SPicture | None]:  # fmt: skip
        return worldfx.shade(item, picture, scene, frame)


DRAWING = SDrawing(effects, _CText(), _CGlyphText(), _CWorld())


def registered() -> SUiSource:
    """The registered Phoenix source, or one without a page where none is registered."""
    return sources.source(sources.PHOENIX) or phoenixsource.make_source(lambda shell: None, (), DRAWING)
