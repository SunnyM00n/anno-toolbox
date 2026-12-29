"""What the preview draws through: a small interface (a quad with a picture, nine-slice, tint, blend and clips; a
text; an outline) and its backend on Qt's painter. A GPU backend (QRhi) can take the painter's place behind the
same calls.

``draw(frame, canvas, pictures, drawing, seconds)`` draws a placed frame (``uicore.drawlist.SFrame``), with the
engine's ``SDrawing``, at a time, which the moving effects
(a scroll, a blink) read and the 3D scene the world effects draw from; ``CPainterCanvas`` is the backend.
docs/rendering/ui-117.md is how the game draws (blend modes, masks); docs/apps/ui-editor.md "The preview" says what differs.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import cast

import numpy as np
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QImageWriter,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTransform,
)

from ..infra import buildcache
from ..uicore import textruns, uvmap
from ..uicore.drawlist import EBlend, SClip, SDrawItem, SFrame
from ..uicore.interfaces import ICanvas, IEffects, IPictureSource, SDrawing
from ..uicore.linebreak import SSized
from ..uicore.lrucache import CLru
from ..uicore.maskcut import drawn_size, masked
from ..uicore.matrices import Matrix, apply, bounds
from ..uicore.picturedecode import SPicture, missing_tint
from ..uicore.textstyle import STextStyle
from ..uicore.worldscene import CScene
from . import worldimage

BLENDS = {EBlend.ADD: QPainter.CompositionMode.CompositionMode_Plus,
          EBlend.MULTIPLY: QPainter.CompositionMode.CompositionMode_Multiply}  # fmt: skip
STAND_IN = (170, 160, 140)  # a placeholder picture: a light neutral tile
IMAGES_KEPT = 512  # Qt images of pictures kept by the painter backend, least recently used out first
TINTED_KEPT = 512  # and their tinted ones
REGION_SIDE = 2048  # the most pixels per side of a picture read through a turned or clamped part


def qtransform(matrix: Matrix) -> QTransform:
    a, b, c, d, tx, ty = matrix
    return QTransform(a, b, c, d, tx, ty)


def item_transform(item: SDrawItem) -> QTransform:
    """An item's matrix, then its plane projection where it has one (``QTransform`` takes row vectors: the transpose)."""
    affine = qtransform(item.matrix)
    if item.homography is None:
        return affine
    h = item.homography
    return affine * QTransform(h[0], h[3], h[6], h[1], h[4], h[7], h[2], h[5], h[8])


def _clip_path(clip: SClip) -> QPainterPath:
    """What a clip cuts to in frame units: its rectangle, or its circular pie."""
    path = QPainterPath()
    if clip.pie is not None:
        x, y, radius, start, turn = clip.pie
        path.moveTo(x, y)
        path.arcTo(QRectF(x - radius, y - radius, 2 * radius, 2 * radius), start, turn)
        path.closeSubpath()
        return qtransform(clip.matrix).map(path)
    width, height = clip.size
    path.addPolygon(
        QPolygonF([QPointF(*apply(clip.matrix, x, y)) for x, y in ((0, 0), (width, 0), (width, height), (0, height))])
    )
    return path


class CPainterCanvas:
    """The painter backend: ``painter`` already carries the zoom and pan (reference space to pixels)."""

    LAYER_FORMAT = QImage.Format.Format_ARGB32_Premultiplied  # what a layer under soft masks is drawn into

    def __init__(self, painter: QPainter, drawing: SDrawing, kept: tuple[CLru, CLru] | None = None) -> None:
        """``kept``: the picture caches (Qt images, tinted ones) of an earlier canvas a repainting page hands on."""
        self.m_drawing = drawing
        self.m_p = painter
        self.m_base = painter.transform()
        self._m_images: CLru = kept[0] if kept else CLru(IMAGES_KEPT)
        self._m_tinted: CLru = kept[1] if kept else CLru(TINTED_KEPT)

    @property
    def kept(self) -> tuple[CLru, CLru]:
        """The picture caches, to give the next canvas."""
        return self._m_images, self._m_tinted

    def _image(self, picture: SPicture) -> QImage:
        held = self._m_images.get(picture.key)
        if held is None:
            rgba = np.ascontiguousarray(picture.rgba)
            height_px, width_px = rgba.shape[:2]
            # the image reads the array's memory (one copy of the pixels, not two): the array is kept with it
            held = (QImage(rgba.data, width_px, height_px, 4 * width_px, QImage.Format.Format_RGBA8888), rgba)
            self._m_images[picture.key] = held
        return held[0]

    def _tint(self, picture: SPicture, rgb: tuple[int, int, int]) -> QImage:
        image = self._image(picture)
        if tuple(rgb) == (255, 255, 255):
            return image
        key = (picture.key, tuple(rgb))
        if key not in self._m_tinted:
            out = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            painter = QPainter(out)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            painter.fillRect(out.rect(), QColor(*rgb))
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            painter.drawImage(0, 0, image)
            painter.end()
            self._m_tinted[key] = out
        return self._m_tinted[key]

    def _color(self, rgb: tuple[int, int, int]) -> QColor:
        """A flat colour (a fill, a text's colour) as this backend draws it: display values here."""
        return QColor(*rgb)

    def _child(self, painter: QPainter) -> CPainterCanvas:
        """A canvas of the same kind over another painter (a layer under soft masks)."""
        return CPainterCanvas(painter, self.m_drawing)

    def effected(self, picture: SPicture | None, fx: dict, seconds: float = 0.0) -> SPicture | None:
        """A picture with an item's effects as this backend draws it (``with_effects``)."""
        return with_effects(picture, fx, self.m_drawing.effects, seconds)

    def _begin(self, item: SDrawItem) -> None:
        self.m_p.save()
        self.m_p.setTransform(self.m_base)
        for clip in item.clips:
            if clip.soft is not None:
                continue  # a soft mask multiplies the item's alpha (layered)
            self.m_p.setClipPath(_clip_path(clip), Qt.ClipOperation.IntersectClip)
        self.m_p.setCompositionMode(BLENDS.get(item.blend, QPainter.CompositionMode.CompositionMode_SourceOver))
        self.m_p.setOpacity(max(0.0, min(1.0, item.alpha)))

    def quad(self, item: SDrawItem, picture: SPicture | None) -> None:
        width, height = item.size
        if width <= 0 or height <= 0 or item.blend == EBlend.NONE:
            return
        self._begin(item)
        self.m_p.setTransform(item_transform(item) * self.m_base)
        if picture is None:
            flat = item.color if item.kind == "fill" else missing_tint(item.color)
            self.m_p.fillRect(QRectF(0, 0, width, height), self._color(flat))
        else:
            if item.nine is not None:  # parts share their edges: smoothed ones would let light through the seams
                self.m_p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            for rect, uv in uvmap.parts(item.size, item.matrix, item.nine, item.uv):
                self._part(picture, item.color, rect, uv, item.uv.address)
        self.m_p.restore()

    def _part(self, picture: SPicture, rgb: tuple[int, int, int], rect: tuple, uv: Matrix, address: int) -> None:
        """One quad of a picture over ``rect`` (x0, y0, x1, y1 in the widget's units), the part ``uv`` takes. Qt draws
        upright parts inside the picture or repeating; a turned part, and one past the edge of a picture that clamps or
        clears, is read pixel by pixel first (``uvmap.region``)."""
        self.m_p.save()
        self.m_p.translate(rect[0], rect[1])
        size = (rect[2] - rect[0], rect[3] - rect[1])
        if uvmap.is_turned(uv) or (address != uvmap.REPEAT and uvmap.is_outside(uv)):
            made = self._region(picture, size, uv, address)
            self.m_p.drawImage(QRectF(0, 0, *size), self._tint(made, rgb))
        else:
            self._tiled(self._tint(picture, rgb), (uv[4], uv[5], uv[0], uv[3]), size)
        self.m_p.restore()

    def _region(self, picture: SPicture, size: tuple[float, float], uv: Matrix, address: int) -> SPicture:
        """The picture a box of ``size`` shows through ``uv``, at the device pixels the box covers."""
        shown = self.m_p.transform()
        scales = (math.hypot(shown.m11(), shown.m12()), math.hypot(shown.m21(), shown.m22()))
        along, down = (max(1, min(REGION_SIDE, math.ceil(side * k))) for side, k in zip(size, scales, strict=True))
        pixels = (along, down)
        key = f"{picture.key}|part {pixels} {uv} {address}"
        return SPicture(key, uvmap.region(picture.rgba, uv, pixels, address))

    def _tiled(self, image: QImage, uv: tuple[float, float, float, float], size: tuple[float, float]) -> None:
        """An upright part ``uv`` (offset, scale) of a picture over a box of ``size``: inside the picture, or past its
        edge where it repeats."""
        uv_x, uv_y, uv_width, uv_height = uv
        if abs(uv_width) < 1e-6:  # a zero scale samples one column (or row) of texels across the box, as a shader does
            uv_x, uv_width = math.floor(uv_x * image.width()) / image.width() % 1.0, 1.0 / image.width()
        if abs(uv_height) < 1e-6:
            uv_y, uv_height = math.floor(uv_y * image.height()) / image.height() % 1.0, 1.0 / image.height()
        if uv_width < 0:  # a negative scale mirrors the picture
            self.m_p.setTransform(QTransform(-1, 0, 0, 1, size[0], 0) * self.m_p.transform())
            uv_x, uv_width = uv_x + uv_width, -uv_width
        if uv_height < 0:
            self.m_p.setTransform(QTransform(1, 0, 0, -1, 0, size[1]) * self.m_p.transform())
            uv_y, uv_height = uv_y + uv_height, -uv_height
        if (
            uv_x >= -uvmap.EPSILON
            and uv_y >= -uvmap.EPSILON
            and max(uv_x + uv_width, uv_y + uv_height) <= 1 + uvmap.EPSILON
        ):
            source_rect = QRectF(uv_x * image.width(), uv_y * image.height(),
                                 uv_width * image.width(), uv_height * image.height())  # fmt: skip
            self.m_p.drawImage(QRectF(0, 0, *size), image, source_rect)
            return
        to_box_x, to_box_y = size[0] / uv_width, size[1] / uv_height
        brush = QBrush(image)  # a texture brush repeats without seams between the tiles
        brush.setTransform(QTransform(to_box_x / image.width(), 0, 0, to_box_y / image.height(),
                                      -uv_x * to_box_x, -uv_y * to_box_y))  # fmt: skip
        self.m_p.fillRect(QRectF(0, 0, *size), brush)

    def text(self, item: SDrawItem) -> None:
        style = item.style or STextStyle()
        if not item.text:
            return
        self._begin(item)
        self.m_p.setTransform(item_transform(item) * self.m_base)
        if self.m_drawing.painter_text is not None:  # the engine draws its text on the painter itself
            self.m_drawing.painter_text(self.m_p, item)
            self.m_p.restore()
            return
        layout = self.m_drawing.text
        font = layout.font(style) or QFont()  # an engine without a font of its own draws with the default
        width, height = (
            plane_side or item_side for plane_side, item_side in zip(style.plane, item.size, strict=True)
        )  # the text aligns in the plane
        laid = layout.lay_out(
            item.text, style, width if style.is_wrapping or style.cut else 0.0, height if style.vcut else 0.0
        )
        metrics = QFontMetricsF(font)
        top = layout.top(style, height, laid, metrics.ascent())
        paths, colors = _text_paths(style, laid, width, top, font, metrics)
        if style.is_clipping and width > 0:
            self.m_p.setClipRect(QRectF(0, -height, width, laid.height_px + 2 * height), Qt.ClipOperation.IntersectClip)
        if style.shadow is not None:
            rgb, alpha, distance, angle_deg = style.shadow
            radians = math.radians(angle_deg)
            self.m_p.save()
            self.m_p.setOpacity(self.m_p.opacity() * alpha)
            self.m_p.translate(distance * math.cos(radians), distance * math.sin(radians))
            for path in paths:
                self.m_p.fillPath(path, self._color(rgb))
            self.m_p.restore()
        if style.outline is not None:  # drawn under the glyphs, half its width outside them
            rgb, alpha = style.outline
            pen = QPen(self._color(rgb), 2 * style.outline_size * style.size)
            pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            self.m_p.save()
            self.m_p.setOpacity(self.m_p.opacity() * alpha)
            for path in paths:
                self.m_p.strokePath(path, pen)
            self.m_p.restore()
        for path, color in zip(paths, colors, strict=True):
            self.m_p.fillPath(path, self._color(color or style.color))
        self.m_p.restore()

    def layered(
        self, item: SDrawItem, masks: list[tuple[SClip, SPicture | None]], draw: Callable[[ICanvas], None]
    ) -> None:
        """Draw ``item`` (by ``draw``) into a layer, multiply the layer by its soft masks, lay it down."""
        device = self.m_p.device()
        min_x, min_y, max_x, max_y = bounds(item.matrix, *item.size)
        rect = self.m_base.mapRect(QRectF(min_x, min_y, max_x - min_x, max_y - min_y)).intersected(
            QRectF(0, 0, device.width(), device.height())
        )
        if rect.width() < 1 or rect.height() < 1:
            return
        box_x, box_y, width, height = (
            int(rect.x()),
            int(rect.y()),
            int(math.ceil(rect.width())) + 1,
            int(math.ceil(rect.height())) + 1,
        )
        ratio = device.devicePixelRatio()  # the layer holds device pixels: a high-DPI screen has more than one a point
        size_px = (math.ceil(width * ratio), math.ceil(height * ratio))
        layer = QImage(*size_px, self.LAYER_FORMAT)
        layer.setDevicePixelRatio(ratio)
        layer.fill(0)
        layer_painter = QPainter(layer)
        layer_painter.setRenderHints(self.m_p.renderHints())
        shift = self.m_base * QTransform.fromTranslate(-box_x, -box_y)
        layer_painter.setTransform(shift)
        draw(self._child(layer_painter))
        layer_painter.end()
        cover = np.ones((size_px[1], size_px[0]), np.float32)
        for clip, picture in masks:
            cover *= _layer_mask(
                clip, picture, shift * QTransform.fromScale(ratio, ratio), size_px, self.m_drawing.effects.soft_step
            )
        pixels = pixel_array(layer)
        out = np.ascontiguousarray((pixels.astype(np.float32) * cover[..., None]).astype(pixels.dtype))
        result = QImage(out.tobytes(), *size_px, out.strides[0], self.LAYER_FORMAT).copy()
        result.setDevicePixelRatio(ratio)
        self.m_p.save()
        self.m_p.setTransform(QTransform())
        self._lay_layer(result, (box_x, box_y), item.blend)
        self.m_p.restore()

    def _lay_layer(self, layer: QImage, at: tuple[int, int], blend: EBlend) -> None:
        """A drawn layer laid down at a pixel of the target by the item's blend, as it would be drawn unmasked."""
        self.m_p.setCompositionMode(BLENDS.get(blend, QPainter.CompositionMode.CompositionMode_SourceOver))
        self.m_p.drawImage(*at, layer)

    def outline(
        self, matrix: Matrix, size_px: tuple[float, float], color: tuple[int, int, int], width_px: float
    ) -> None:
        size_width, size_height = size_px
        self.m_p.save()
        self.m_p.setTransform(self.m_base)
        pen = QPen(self._color(color))
        pen.setCosmetic(True)
        pen.setWidthF(width_px)
        self.m_p.setPen(pen)
        poly = QPolygonF(
            [
                QPointF(*apply(matrix, x, y))
                for x, y in ((0, 0), (size_width, 0), (size_width, size_height), (0, size_height), (0, 0))
            ]
        )
        self.m_p.drawPolyline(poly)
        self.m_p.restore()


def _text_paths(style: STextStyle, laid, width: float, top: float, font: QFont,
                metrics: QFontMetricsF) -> tuple[list[QPainterPath], list]:  # fmt: skip
    """The laid lines as glyph outlines of the Qt font with each path's own colour (None: the label's): one a line,
    or one a run where the text has several looks (a bold or slanted font of Qt's own)."""
    sized = SSized(metrics.horizontalAdvance, metrics.height(), metrics.ascent())
    plain = "".join(part.text for part in style.runs)
    paths, colors = [], []
    for line in textruns.placed_lines(laid, plain, style.align, width, sized, style.inline):
        whole = textruns.SPiece(line.line, 0.0, 0.0, textruns.STextRun(line.line))
        for piece in textruns.pieces(line, style.runs, sized, style.inline) if style.runs else [whole]:
            if piece.picture >= 0:
                continue
            look = QFont(font)
            look.setBold(font.bold() or piece.run.is_bold)
            look.setItalic(font.italic() or piece.run.is_italic)
            path = QPainterPath()
            path.addText(QPointF(line.x + piece.x, top + line.text_y + metrics.ascent()), look, piece.text)
            paths.append(path)
            colors.append(piece.run.color)
    return paths, colors


class _CImagePixels(np.ndarray):
    """Pixels read from a ``QImage``'s bytes that keep the image alive: the bytes are the image's, so an array (or a slice
    of it) that outlived the image would read freed memory."""

    m_image: QImage | None = None

    def __array_finalize__(self, obj) -> None:
        self.m_image = getattr(obj, "m_image", None)


def save_png(image: QImage, path: Path) -> Path:
    """``image`` as a PNG file at ``path``, whole or not at all: encoded in memory, then written atomically."""
    png = QBuffer()
    png.open(QIODevice.OpenModeFlag.WriteOnly)
    if not QImageWriter(png, QByteArray(b"PNG")).write(image):
        raise OSError(f"{path}: the picture could not be written")
    buildcache.write_atomic(path, bytes(png.data().data()))
    return path


def pixel_array(image: QImage) -> np.ndarray:
    """A 32-bit or a float premultiplied picture's pixels as ``(h, w, 4)`` (a view of its rows, without the padding;
    it keeps the image alive)."""
    if image.format() == QImage.Format.Format_RGBA32FPx4_Premultiplied:
        texels = np.frombuffer(image.constBits(), np.float32).reshape(image.height(), image.bytesPerLine() // 16, 4)
    else:
        texels = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine() // 4, 4)
    shown = texels[:, : image.width()].view(_CImagePixels)
    shown.m_image = image
    return shown


def _layer_mask(
    clip: SClip, picture: SPicture | None, transform: QTransform, size_px: tuple[int, int], soft_step: Callable
) -> np.ndarray:
    """A soft mask's coverage over a layer of ``size_px`` pixels: its picture's alpha, smooth-stepped, inside its
    rectangle; outside it nothing passes, or everything where the mask is exclusive (ui-117.md section 3). Sampled at
    each pixel centre, bilinearly in floating point as the game's shader does: Qt's bilinear steps visibly where a
    small picture is stretched a hundredfold (the object menus' glow mask). A run of pieces (``picture``: one per
    piece) covers what any of them covers."""
    if clip.pieces:
        return np.maximum.reduce(
            [
                _layer_mask(piece, own, transform, size_px, soft_step)
                for piece, own in zip(clip.pieces, cast("tuple", picture), strict=True)
            ]
        )
    outside = 1.0 if (clip.soft or {}).get("ExclusiveMask") else 0.0
    to_mask, is_invertible = (qtransform(clip.matrix) * transform).inverted()
    width_px, height_px = size_px
    if not is_invertible or min(clip.size) <= 0:
        return np.full((height_px, width_px), outside, np.float32)
    x = np.arange(width_px, dtype=np.float32)[None, :] + 0.5
    y = np.arange(height_px, dtype=np.float32)[:, None] + 0.5
    u = (to_mask.m11() * x + to_mask.m21() * y + to_mask.dx()) / clip.size[0]
    v = (to_mask.m12() * x + to_mask.m22() * y + to_mask.dy()) / clip.size[1]
    inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    alpha = 1.0
    if picture is not None:
        a, b, c, d, tx, ty = clip.uv.matrix  # the mask picture's part, read by its address mode
        at_u, at_v = a * u + c * v + tx, b * u + d * v + ty
        if clip.uv.address == uvmap.REPEAT:
            at_u, at_v = (np.where((t < 0) | (t > 1), t % 1.0, t) for t in (at_u, at_v))
        alpha = _sampled(picture.rgba[..., 3], at_u, at_v)
        if clip.uv.address == uvmap.BORDER:
            alpha = np.where((at_u < 0) | (at_u > 1) | (at_v < 0) | (at_v > 1), 0.0, alpha)
    return np.where(inside, soft_step(alpha, clip.soft or {}), outside).astype(np.float32)


def _sampled(alpha: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """A picture's alpha channel at the places ``u``, ``v`` (0..1 across it), bilinear, its edge texels repeated."""
    texels = alpha.astype(np.float32) / (1.0 if alpha.dtype == np.float32 else 255.0)
    height, width = texels.shape
    x, y = np.clip(u * width - 0.5, 0, width - 1), np.clip(v * height - 0.5, 0, height - 1)
    left, top = x.astype(np.intp), y.astype(np.intp)
    right, bottom = np.minimum(left + 1, width - 1), np.minimum(top + 1, height - 1)
    along, down = x - left, y - top
    upper = texels[top, left] * (1 - along) + texels[top, right] * along
    lower = texels[bottom, left] * (1 - along) + texels[bottom, right] * along
    return upper * (1 - down) + lower * down


_g_effected: CLru = CLru(400)  # key -> (the picture it was made from, the result); an engine may bring its own


def with_effects(picture: SPicture | None, fx: dict, effects: IEffects, seconds: float = 0.0) -> SPicture | None:
    """A picture with an item's effects applied (cached by picture and values; a moving effect, a scroll or a blink,
    also by the step of ``seconds`` it is made for: a blink and a scroll read the time, nothing else does)."""
    if picture is None or not fx:
        return picture
    step = round(seconds / effects.STEP_SECONDS) if effects.moving(fx) else 0
    key = (picture.key, repr(sorted(fx.items())), step)
    own = getattr(effects, "cache", None)  # an engine's own, so the engines do not push each other's out
    cache = _g_effected if own is None else own
    kept = cache.get(key)
    if kept is None or kept[0] is not picture:  # another picture of the same name (another game) is made anew
        made = SPicture(f"{picture.key}|{key[1]}|{step}", effects.apply(picture.rgba, fx, step * effects.STEP_SECONDS))
        kept = (picture, made)
        cache[key] = kept  # the least recently used goes when it is full
    return kept[1]


def moves(frame: SFrame, effects: IEffects) -> bool:
    """Whether a picture of ``frame`` has an effect that changes with time (the preview then runs its clock)."""
    return any(item.kind == "image" and effects.moving(item.effects) for item in frame.items)


def _stand_in(canvas: ICanvas, item: SDrawItem, name: str) -> None:
    """A picture the game names at run time, as a neutral tile with the slot's name, where the game has no icon file
    to show (the picture source's ``sample``; the Checks list says so)."""
    canvas.quad(SDrawItem("box", item.matrix, item.size, STAND_IN, item.alpha, clips=item.clips), None)
    style = STextStyle(size=max(6.0, min(14.0, item.size[1] / 3)), color=(30, 30, 30), align=1, is_wrapping=True)
    canvas.text(SDrawItem("text", item.matrix, item.size, alpha=item.alpha, text=name, style=style, clips=item.clips))


def draw(
    frame: SFrame, canvas: ICanvas, pictures: IPictureSource | None, drawing: SDrawing, seconds: float = 0.0,
    world: CScene | None = None, zoom: float = 1.0,
) -> None:  # fmt: skip
    """Every draw item of ``frame`` in order; masks clip and are not drawn themselves, soft ones through a layer.
    ``world`` is the 3D scene behind the frame: the effects that read it (``IWorldShade``) draw from it. ``zoom``:
    the device pixels per frame unit, which pictures are decoded for."""
    for item in frame.items:
        if item.is_mask:
            continue
        item, masks = masked(item, pictures, zoom) if item.clips else (item, [])
        if masks:
            canvas.layered(
                item,
                masks,
                lambda target_canvas, it=item: _draw_item(
                    target_canvas, it, pictures, drawing, seconds, world, frame.size, zoom
                ),
            )
        else:
            _draw_item(canvas, item, pictures, drawing, seconds, world, frame.size, zoom)


def _draw_item(canvas: ICanvas, item: SDrawItem, pictures: IPictureSource | None, drawing: SDrawing,
               seconds: float = 0.0, world: CScene | None = None, size_px: tuple[float, float] = (0.0, 0.0),
               zoom: float = 1.0) -> None:  # fmt: skip
    shown = drawn_size(item.matrix, item.size, zoom, item.uv) if item.kind == "image" else item.size
    if item.nine is not None:  # the border keeps its natural size, so a box smaller than that needs as many texels
        shown = tuple(max(drawn, natural * zoom) for drawn, natural in zip(shown, item.size, strict=True))
    slot = item.picture.slot if item.kind == "image" and item.picture is not None else None
    if slot is not None:
        picture = pictures.sample(slot, shown) if pictures is not None else None
        if picture is not None:  # a real icon of the game stands in for the picture the game names at run time
            canvas.quad(item, canvas.effected(picture, item.effects, seconds))
        else:
            _stand_in(canvas, item, slot)
    elif (
        item.kind == "image" and world is None and drawing.world and drawing.world.is_hidden_without_scene(item.effects)
    ):
        return  # its own colour never reaches the pixel: without a scene behind there is nothing to show
    elif item.kind == "image":
        picture = pictures.get(item.picture, shown) if pictures is not None else None
        if world is not None and drawing.world and drawing.world.reads_scene(item.effects):
            item, picture = drawing.world.shade(item, picture, world, size_px)
        canvas.quad(item, canvas.effected(picture, item.effects, seconds))
    elif item.kind == "text":
        canvas.text(item)
    elif item.kind == "fill":
        canvas.quad(item, None)
    elif item.kind == "video":
        canvas.quad(SDrawItem("box", item.matrix, item.size, (40, 40, 60), item.alpha, clips=item.clips), None)


def render(
    frame: SFrame,
    pictures: IPictureSource | None,
    drawing: SDrawing,
    zoom: float = 1.0,
    background=(30, 30, 34),
    seconds: float = 0.0,
    world: CScene | None = None,
) -> QImage:
    """The frame as a picture at ``zoom`` (an offscreen preview: screenshots, tests); over ``world``, the scene
    behind the UI, when one is given."""
    width, height = max(1, round(frame.size[0] * zoom)), max(1, round(frame.size[1] * zoom))
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(*background))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(zoom, zoom)
    if world is not None:
        painter.drawImage(QRectF(0, 0, frame.size[0], frame.size[1]), worldimage.to_qimage(world))
    draw(frame, CPainterCanvas(painter, drawing), pictures, drawing, seconds, world, zoom)
    painter.end()
    return image
