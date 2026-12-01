"""The reference backend: the preview's painter drawing a placed frame as the game's UI shader does, in linear light
and floating point, on the CPU and without a display.

``render_target(frames, pictures, window_px)`` draws one or more placed scenes into the UI target (premultiplied
linear rgba, float32) at the window's size; ``lightspace.compose`` and ``lightspace.display`` turn it into the
picture the game shows. ``CLinearCanvas`` is the backend: pictures, tints and effects in linear light, text from its
glyph curves where its style's font has glyph data (``STextStyle.face``, ``uiengine.glyphcover``). docs/ui/phoenix-engine.md sections 3.2 and 5
"E4 as built" say what it follows and what is still the preview's.
"""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QTransform

from ..uiengine import effects, glyphcover, labels, lightspace, textmetrics
from ..uiengine.glyphcover import CGlyphFace, SRun
from ..uiengine.labels import STextStyle
from ..uiengine.layout import SDrawItem, SFrame
from ..uiengine.pictures import CPictures, SPicture, missing_tint
from . import fonts
from .canvas import CPainterCanvas, draw, pixel_array, qtransform
from .worldscene import CScene

LINEAR_FORMAT = QImage.Format.Format_RGBA32FPx4_Premultiplied
MULTIPLY = 3  # BlendingMode multiply (ui-117.md section 3)
# a box without a picture: white texels, tinted (two by two: Qt fills a one-texel picture in eight bits)
FLAT = SPicture("|flat", np.ones((2, 2, 4), np.float32))


def float_image(texels: np.ndarray) -> QImage:
    """Premultiplied float rgba ``(h, w, 4)`` as a Qt picture of the linear format (a copy)."""
    texels = np.ascontiguousarray(texels, np.float32)
    height, width = texels.shape[:2]
    return QImage(texels.tobytes(), width, height, texels.strides[0], LINEAR_FORMAT).copy()


class CKept:
    """The pictures a reference backend made in linear light, kept from one drawing to the next (the preview's):
    read, tinted, with effects and faded by an alpha, by key; ``trim`` keeps them bounded."""

    LIMIT = 600  # pictures of each kind kept at most [I]: an editor's scene holds a few hundred

    def __init__(self) -> None:
        self.m_images: dict[str, QImage] = {}
        self.m_tinted: dict[tuple, QImage] = {}
        self.m_effected: dict[tuple, SPicture] = {}
        self.m_faded: dict[tuple, SPicture] = {}

    def trim(self) -> None:
        """Start afresh where a kind holds more than ``LIMIT`` (a long play of a scroll makes a picture a step)."""
        for kept in (self.m_images, self.m_tinted, self.m_effected, self.m_faded):
            if len(kept) > self.LIMIT:
                kept.clear()


class CLinearCanvas(CPainterCanvas):
    """The painter backend over a float target: every colour in linear light, glyphs drawn from their curves. A quad
    covers the pixels whose centre it holds and carries its alpha in floating point, as the game's rasterizer and
    shader do (a painter's opacity has eight bits); ``render_target`` draws without antialiasing."""

    LAYER_FORMAT = LINEAR_FORMAT

    def __init__(self, painter: QPainter, kept: CKept | None = None) -> None:
        super().__init__(painter)
        self.m_kept = kept if kept is not None else CKept()
        self._m_images, self._m_tinted = self.m_kept.m_images, self.m_kept.m_tinted
        self._m_effected, self._m_faded = self.m_kept.m_effected, self.m_kept.m_faded
        self.m_is_layer = False  # a layer under soft masks (``_child``), laid down by the item's blend

    def _image(self, picture: SPicture) -> QImage:
        image = self._m_images.get(picture.key)
        if image is None:
            straight = picture.rgba if picture.rgba.dtype == np.float32 else lightspace.straight_linear(picture.rgba)
            image = self._m_images[picture.key] = float_image(lightspace.premultiplied(straight))
        return image

    def _tint(self, picture: SPicture, rgb: tuple[int, int, int]) -> QImage:
        image = self._image(picture)
        if tuple(rgb) == (255, 255, 255):
            return image
        key = (picture.key, tuple(rgb))
        if key not in self._m_tinted:  # the vertex colour multiplies the texel in linear light
            texels = pixel_array(image).copy()
            texels[..., :3] *= lightspace.tint(rgb)
            self._m_tinted[key] = float_image(texels)
        return self._m_tinted[key]

    def _color(self, rgb: tuple[int, int, int]) -> QColor:
        red, green, blue = (float(value) for value in lightspace.tint(rgb))
        return QColor.fromRgbF(red, green, blue, 1.0)

    def _child(self, painter: QPainter) -> CLinearCanvas:
        child = CLinearCanvas(painter, self.m_kept)
        child.m_is_layer = True
        return child

    def _faded(self, item: SDrawItem, picture: SPicture | None) -> tuple[SDrawItem, SPicture]:
        """The item at full alpha with a picture that carries its alpha (straight linear float32); a box without a
        picture is a flat picture in the stand-in tint (``missing_tint``)."""
        alpha = max(0.0, min(1.0, float(item.alpha)))
        if picture is None:
            item = replace(item, color=missing_tint(item.color), nine=None, uv_offset_scale=(0.0, 0.0, 1.0, 1.0))
            picture = FLAT
        if alpha >= 1.0:
            return item, picture
        key = (picture.key, alpha)
        faded = self._m_faded.get(key)
        if faded is None:
            straight = picture.rgba if picture.rgba.dtype == np.float32 else lightspace.straight_linear(picture.rgba)
            straight = straight.astype(np.float32, copy=True)
            straight[..., 3] *= alpha
            faded = self._m_faded[key] = SPicture(f"{picture.key}|alpha {alpha!r}", straight)
        return replace(item, alpha=1.0), faded

    def quad(self, item: SDrawItem, picture: SPicture | None) -> None:
        item, picture = self._faded(item, picture)
        if self.m_is_layer:  # a layer holds the item alone: its blend is the layer's when it is laid down
            super().quad(replace(item, blend=0), picture)
            return
        if item.blend != MULTIPLY:
            super().quad(item, picture)
            return
        unblended = replace(item, blend=0)  # drawn into a layer of its own, then multiplied into the target
        self.layered(item, [], lambda target: CPainterCanvas.quad(target, unblended, picture))

    def _lay_layer(self, layer: QImage, at: tuple[int, int], blend: int) -> None:
        """Multiply by the shader's rule, ``below x colour + below x (1 - alpha)`` with the colour premultiplied, the
        alpha below kept [I]: over nothing it shows nothing (docs/rendering/ui-117.md section 3)."""
        if blend != MULTIPLY:
            super()._lay_layer(layer, at, blend)
            return
        device = self.m_p.device()
        x0, y0 = max(at[0], 0), max(at[1], 0)
        x1, y1 = min(at[0] + layer.width(), device.width()), min(at[1] + layer.height(), device.height())
        if x1 <= x0 or y1 <= y0:
            return
        below = pixel_array(device)[y0:y1, x0:x1].astype(np.float32)
        colour = pixel_array(layer)[y0 - at[1] : y1 - at[1], x0 - at[0] : x1 - at[0]]
        below[..., :3] *= colour[..., :3] + 1.0 - colour[..., 3:4]
        self.m_p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        self.m_p.drawImage(x0, y0, float_image(below))

    def effected(self, picture: SPicture | None, fx: dict, seconds: float = 0.0) -> SPicture | None:
        """The picture with its effects run in linear light (``effects.apply_linear``), kept for this canvas."""
        if picture is None or not fx:
            return picture
        step = round(seconds / effects.STEP_SECONDS) if effects.moving(fx) else 0
        key = (picture.key, repr(sorted(fx.items())), step)
        if key not in self._m_effected:
            made = effects.apply_linear(picture.rgba, fx, step * effects.STEP_SECONDS)
            self._m_effected[key] = SPicture(f"{picture.key}|{key[1]}|{step}|linear", made)
        return self._m_effected[key]

    def text(self, item: SDrawItem) -> None:
        style = item.style or STextStyle()
        face = style.face if isinstance(style.face, CGlyphFace) and item.text else None
        if face is None:  # no glyph data (another game, a distance-field font): the font file through Qt, smoothed
            self.m_p.save()
            self.m_p.setRenderHint(QPainter.RenderHint.Antialiasing)
            super().text(item)
            self.m_p.restore()
            return
        self._begin(item)
        self.m_p.setOpacity(1.0)  # the runs carry the item's alpha in floating point (``_lay``)
        item_alpha = max(0.0, min(1.0, float(item.alpha)))
        total = qtransform(item.matrix) * self.m_base
        self.m_p.setTransform(total)
        width, height = (plane_side or item_side for plane_side, item_side in zip(style.plane, item.size, strict=True))
        laid = fonts.lay_out(item.text, style, width if style.wrap or style.cut else 0.0, height if style.vcut else 0.0)
        if style.clip and width > 0:
            self.m_p.setClipRect(QRectF(0, -height, width, laid.height_px + 2 * height), Qt.ClipOperation.IntersectClip)
        scale = (math.hypot(total.m11(), total.m12()) or 1e-9, math.hypot(total.m21(), total.m22()) or 1e-9)
        shift = (total.dx() - math.floor(total.dx()), total.dy() - math.floor(total.dy()))
        runs = _runs(face, style, laid, (width, height), scale, shift)
        # a grid pixel is a device pixel where the label is not rotated: glyphs are evaluated where they are shown
        self.m_p.setTransform(
            QTransform(1 / scale[0], 0, 0, 1 / scale[1], -shift[0] / scale[0], -shift[1] / scale[1]) * total
        )
        if style.shadow is not None:
            rgb, alpha, distance, angle_deg = style.shadow
            radians = math.radians(angle_deg)
            offset = (distance * math.cos(radians) * scale[0], distance * math.sin(radians) * scale[1])
            self._lay(runs, rgb, alpha * item_alpha, offset)
        if style.outline is not None:
            rgb, alpha = style.outline
            radius_px = style.outline_size * style.size * (scale[0] + scale[1]) / 2
            self._lay([glyphcover.dilate(found, radius_px) for found in runs], rgb, alpha * item_alpha)
        self._lay(runs, style.color, item_alpha)
        self.m_p.restore()

    def _lay(self, runs: list[SRun], rgb, alpha: float, offset: tuple[float, float] = (0.0, 0.0)) -> None:
        """Each run's coverage times ``alpha`` as a premultiplied picture of one colour, laid at its place (moved by
        ``offset``)."""
        colour = lightspace.tint(rgb)
        for found in runs:
            cover = found.cover * alpha
            texels = np.empty(found.cover.shape + (4,), np.float32)
            texels[..., :3], texels[..., 3] = cover[..., None] * colour, cover
            self.m_p.drawImage(QPointF(found.left + offset[0], found.top + offset[1]), float_image(texels))


def _runs(face: CGlyphFace, style: STextStyle, laid, plane: tuple[float, float], scale, shift) -> list[SRun]:
    """The laid lines' coverage on the grid of device pixels: aligned in the plane by the advances the measure takes
    (kerning, ligatures, tabular figures), the first baseline the glyph data's ascent below the text's top (the line
    breaks are the layout's, ``fonts.lay_out``)."""
    width, height = plane
    ascent = face.m_ascent * style.size
    top = labels.text_top(style.valign, height, laid.height_px, ascent, laid.first)
    pixels_per_em = (style.size * scale[0], style.size * scale[1])
    is_tabular, has_ligatures = style.numbers_style in textmetrics.TABULAR, style.standard_ligatures
    out = []
    for i, line in enumerate(laid.lines):
        free = width - face.advance_em(line, is_tabular, has_ligatures) * style.size  # below 0: past the plane
        x = {1: free / 2, 2: free}.get(style.align, 0.0)
        baseline = top + i * laid.line_height + ascent
        origin = (x * scale[0] + shift[0], baseline * scale[1] + shift[1])
        found = glyphcover.run(face, line, pixels_per_em, origin, is_tabular, has_ligatures)
        if found is not None:
            out.append(found)
    return out


def render_target(
    frames: list[SFrame],
    pictures: CPictures | None,
    window_px: tuple[int, int],
    seconds: float = 0.0,
    world: CScene | None = None,
    kept: CKept | None = None,
) -> np.ndarray:
    """The UI target after ``frames`` (scenes stacked in the order given) are drawn at the window's size: premultiplied
    linear rgba float32 ``(h, w, 4)``, cleared to ``lightspace.CLEAR``; each frame's reference space is stretched per
    axis to the window, as the game stretches a scene's root. ``world``: the 3D scene the world effects read;
    ``kept``: the pictures kept from an earlier drawing (one drawing at a time uses it)."""
    width, height = window_px
    image = QImage(width, height, LINEAR_FORMAT)
    image.fill(QColor.fromRgbF(*lightspace.CLEAR))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)  # no antialiasing: edges at pixel centres
    if kept is not None:
        kept.trim()
    canvas = CLinearCanvas(painter, kept)
    for frame in frames:
        painter.resetTransform()
        if frame.size[0] > 0 and frame.size[1] > 0:
            painter.scale(width / frame.size[0], height / frame.size[1])
        canvas.m_base = painter.transform()
        draw(frame, canvas, pictures, seconds, world)
    painter.end()
    return pixel_array(image).copy()


def save_rgb(rgb: np.ndarray, path: Path) -> Path:
    """8-bit rgb ``(h, w, 3)`` as a PNG file, replaced whole."""
    rgb = np.ascontiguousarray(rgb, np.uint8)
    height, width = rgb.shape[:2]
    image = QImage(rgb.tobytes(), width, height, rgb.strides[0], QImage.Format.Format_RGB888)
    part = path.with_name(path.name + ".part")
    if not image.save(str(part), "PNG"):
        raise OSError(f"{part}: the picture could not be written")
    part.replace(path)
    return path


def load_rgb(path: Path) -> np.ndarray:
    """A screenshot (JPEG, PNG) as 8-bit rgb ``(h, w, 3)``."""
    image = QImage(str(path))
    if image.isNull():
        raise OSError(f"{path}: not a picture Qt reads")
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    texels = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())
    return texels[:, : 3 * image.width()].reshape(image.height(), image.width(), 3).copy()
