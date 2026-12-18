"""What the drawing backends ask of the Fire UI source (Qt): pictures, colour transforms, text, and a movie's metrics.

``CFirePictures`` is the picture source of one movie: ``image:`` references are the movie's bitmaps (through the
page's loader), ``shape:`` references vector shapes and ``mask:`` references mask outlines, both rasterised by
``uirender`` at the size they are drawn at. ``EFFECTS`` is the colour transform of a placement as the picture effect;
``drawing_of`` the ``SDrawing`` whose text the page draws on the painter with the font the movie names.
docs/ui/source-layers.md, package 8.
"""

from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QTransform

from ..formats import feuread as fr
from ..formats import feushape
from ..uicore import lightspace
from ..uicore.drawlist import SDrawItem, SPictureRef
from ..uicore.interfaces import CNoLayout, SDrawing
from ..uicore.picturedecode import SPicture
from ..uicore.textstyle import EAlign, STextStyle
from ..uiedit import canvas
from . import fireplace, uirender

MAX_SIDE = 4096  # a shape is rasterised at most this wide or high
TWIPS = fireplace.TWIPS


def _clamp_table(multiplier: float, offset: float) -> bytes:
    return bytes(max(0, min(255, int(value * multiplier + offset))) for value in range(256))


class _CEffects:
    """A placement's colour transform as the picture effect (``uicore.interfaces.IEffects``): none moves."""

    STEP_SECONDS = 0.0

    def moving(self, effects: dict) -> bool:
        return False

    def apply(self, rgba, effects: dict, seconds: float = 0.0):
        found = effects.get(fireplace.CX)
        if found is None:
            return rgba
        multipliers, offsets = found["multipliers"], found["offsets"]
        out = rgba.copy()
        for channel in range(4):
            table = np.frombuffer(
                _clamp_table(multipliers[channel] if channel < 3 else 1.0, offsets[channel]), np.uint8
            )
            out[..., channel] = table[rgba[..., channel]]
        return out

    def apply_linear(self, rgba, effects: dict, seconds: float = 0.0):
        return lightspace.straight_linear(self.apply(rgba, effects, seconds))

    def soft_ends(self, values: dict) -> tuple[float, float]:
        return 0.0, 1.0

    def soft_step(self, alpha, values: dict):
        return alpha


EFFECTS = _CEffects()


def _array(image: QImage, key: str) -> SPicture:
    shown = image.convertToFormat(QImage.Format.Format_RGBA8888)  # held while its pixels are copied
    return SPicture(key, canvas.pixel_array(shown).copy())


class CFirePictures:
    """The pictures of one movie for the drawing backends (``uicore.interfaces.IPictureSource``); ``images`` gives the
    picture of an image tag (``uirender.ImageLoader``), ``fonts`` the page's font choice."""

    def __init__(self, movie: fr.SMovie, images: uirender.ImageLoader | None = None, fonts=None) -> None:
        self.m_renderer = uirender.CRenderer(movie, images, fonts)

    def get(self, ref: SPictureRef | None, size_px: tuple[float, float] = (0.0, 0.0)) -> SPicture | None:
        if ref is None or ":" not in ref.name:
            return None
        kind, _, number = ref.name.partition(":")
        cid = int(number)
        if kind == "image":
            picture = self.m_renderer.picture_of(cid)
            return _array(picture, ref.name) if picture is not None else None
        if kind in ("shape", "mask"):
            return self._rasterised(kind, cid, size_px, ref.name)
        return None

    def sample(self, slot: str, size_px: tuple[float, float] = (0.0, 0.0)) -> SPicture | None:
        return None

    def _rasterised(self, kind: str, cid: int, size_px: tuple[float, float], name: str) -> SPicture | None:
        left, right, top, bottom = self.m_renderer.outline_bounds(cid) if kind == "mask" else self._shape_bounds(cid)
        natural = ((right - left) / TWIPS, (bottom - top) / TWIPS)
        if min(natural) <= 0:
            return None
        width = max(1, min(MAX_SIDE, math.ceil(size_px[0] or natural[0])))
        height = max(1, min(MAX_SIDE, math.ceil(size_px[1] or natural[1])))
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor(0, 0, 0, 0))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setTransform(
            QTransform(width / (right - left), 0, 0, height / (bottom - top), 0, 0).translate(-left, -top)
        )
        if kind == "mask":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255))
            painter.drawPath(self.m_renderer.outline_path(cid))
        else:
            self.m_renderer.draw_character(painter, cid)
        painter.end()
        return _array(image, f"{name}@{width}x{height}")

    def _shape_bounds(self, cid: int) -> tuple[int, int, int, int]:
        return feushape.read_shape(self.m_renderer.m_defs[cid]).bounds


class CFireMetrics:
    """The size of a text in a family at a pixel size, from Qt's font metrics (``uicore.interfaces.IMetrics``)."""

    def measure(self, text: str, style: STextStyle, width_px: float) -> tuple[float, float]:
        font = QFont(style.family or style.font or "Arial")
        font.setPixelSize(max(1, round(style.size)))
        box = QFontMetricsF(font).boundingRect(
            QRectF(0, 0, width_px if (style.is_wrapping and width_px > 0) else 1e6, 1e6),
            int(Qt.TextFlag.TextWordWrap if style.is_wrapping else 0), text,
        )  # fmt: skip
        return box.width(), box.height()

    def family(self, font: str | None, language: str) -> tuple[str | None, float]:
        return font, 1.0


def _text_painter(renderer: uirender.CRenderer):
    """The painter's text of one movie: the item's box in device pixels, the font its style names, drawn unscaled
    (Qt draws no text through a scaling transform on every platform), as ``uirender`` does."""

    def draw(painter: QPainter, item: SDrawItem) -> None:
        style = item.style or STextStyle()
        box = painter.transform().mapRect(QRectF(0, 0, *item.size))
        scale = box.height() / max(item.size[1], 1e-6)
        font_ref = next((font for font in renderer.m_fonts.values() if font.name == style.font), None)
        font = renderer.text_font(font_ref, max(round(style.size * scale), 1))
        align = {EAlign.LEFT: Qt.AlignmentFlag.AlignLeft, EAlign.RIGHT: Qt.AlignmentFlag.AlignRight,
                 EAlign.CENTER: Qt.AlignmentFlag.AlignHCenter, EAlign.JUSTIFY: Qt.AlignmentFlag.AlignJustify}[
            EAlign(style.align)]  # fmt: skip
        flags = int(align | Qt.AlignmentFlag.AlignTop) | (int(Qt.TextFlag.TextWordWrap) if style.is_wrapping else 0)
        painter.save()
        painter.resetTransform()
        painter.setFont(font)
        painter.setPen(QColor(*style.color))
        painter.drawText(box, flags, item.text)
        painter.restore()

    return draw


def drawing_of(pictures: CFirePictures) -> SDrawing:
    """The ``SDrawing`` of a movie: its colour transforms, and its text drawn on the painter with the movie's fonts."""
    return SDrawing(EFFECTS, CNoLayout(), painter_text=_text_painter(pictures.m_renderer))


def game_loader(ui) -> uirender.ImageLoader:
    """The picture loader of a game install (``ui2205.CUiFiles``): a game PNG, or the cut and turned entry of an atlas;
    the edit file's replacements are the page's own (``uiwindow``)."""
    atlases: dict[str, QImage] = {}

    def load(image: fr.SExternalImage) -> QImage | None:
        if image.atlas_name:
            found = ui.atlas_entry(image.atlas_name)
            if found is None:
                return None
            atlas, entry = found
            if atlas not in atlases:
                atlases[atlas] = QImage.fromData(ui.file(atlas))
            x, y, width, height = entry.footprint
            placed = atlases[atlas].copy(x, y, width, height)
            return placed.transformed(QTransform().rotate(-90 * entry.quarter_turns)) if entry.quarter_turns else placed
        data = ui.image(image.path)
        return QImage.fromData(data) if data else None

    return load
