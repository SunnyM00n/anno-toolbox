"""A placed frame as GPU batches: the drawing backend's calls (``interfaces.ICanvas``) turned into vertex runs by the
game's pixel rule, for the interactive backend on the GPU (docs/ui/phoenix-engine.md section 3.2).

``CBatcher`` is the canvas: each quad becomes two triangles in the reference space with its tint in linear light,
multiplied by its alpha (the UI target holds premultiplied colour), nine-slice pictures nine quads, and the masks over
it clip records. A job joins the batch before it when the picture, the blend and the clips agree (the game's batcher
merges with the last batch only). A text is a job of its own for the backend. docs/rendering/ui-117.md sections 2, 3.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from . import effects, lightspace
from .interfaces import ICanvas
from .layouttypes import SClip, SDrawItem
from .matrices import Matrix, apply, invert
from .pictures import SPicture, missing_tint

FLOATS = 8  # per vertex: x, y in the reference space, u, v, then the premultiplied colour r, g, b, a in linear light
MAX_CLIPS = 8  # the game's draw call holds up to eight mask records; further ones are left out [I]
SOFT_GRADIENT_MIN = 1e-4  # as the reference painter's soft step (``effects.soft_step``)
NORMAL, ADD, MULTIPLY, NONE = 0, 2, 3, 4  # BlendingMode values (ui-117.md section 3)


@dataclass(frozen=True)
class SClipRecord:
    """One mask over a batch: the inverse of its matrix (the reference space into its own units), its size, and for
    a soft mask its picture and the smooth step's ends, inverted or exclusive as its values say."""

    inverse: Matrix
    size: tuple[float, float]
    picture: SPicture | None = None
    is_soft: bool = False
    step: tuple[float, float] = (0.0, 1.0)
    is_exclusive: bool = False

    @property
    def key(self) -> tuple:
        return (self.inverse, self.size, self.picture.key if self.picture is not None else None, self.is_soft,
                self.step, self.is_exclusive)  # fmt: skip


@dataclass
class SBatch:
    """One draw call: ``kind`` "quads" (``vertices``, FLOATS per vertex, three per triangle) or "text" (``item``,
    drawn by the backend's text path), its picture (None: the vertex colour alone), its blend and its clips."""

    kind: str
    picture: SPicture | None = None
    blend: int = NORMAL
    clips: tuple[SClipRecord, ...] = ()
    parts: list[np.ndarray] = field(default_factory=list)
    item: SDrawItem | None = None

    @property
    def vertices(self) -> np.ndarray:
        return np.concatenate(self.parts) if self.parts else np.zeros((0, FLOATS), np.float32)

    def joins(self, picture: SPicture | None, blend: int, clips: tuple[SClipRecord, ...]) -> bool:
        same_picture = (picture.key if picture is not None else None) == (
            self.picture.key if self.picture is not None else None
        )
        return self.kind == "quads" and same_picture and blend == self.blend and _keys(clips) == _keys(self.clips)


def _keys(clips: tuple[SClipRecord, ...]) -> tuple:
    return tuple(clip.key for clip in clips)


def linear_colour(color: tuple[int, int, int], alpha: float) -> tuple[float, float, float, float]:
    """A tint in linear light, multiplied by its alpha (the vertex colour of the game's shader)."""
    alpha = max(0.0, min(1.0, float(alpha)))
    rgb = lightspace.tint(color)
    return (float(rgb[0]) * alpha, float(rgb[1]) * alpha, float(rgb[2]) * alpha, alpha)


def soft_step_ends(values: dict) -> tuple[float, float]:
    """A soft mask's smooth step: where it starts and ends on the picture's alpha (swapped when inverted), as the
    reference painter reads the effect's values (``effects.soft_step``)."""
    low = float(values.get("AlphaThreshold") or 0.0)
    high = low + max(float(values.get("AlphaGradient") or 0.0), SOFT_GRADIENT_MIN)
    return (high, low) if values.get("InverseThreshold") else (low, high)


def clip_record(clip: SClip, picture: SPicture | None = None) -> SClipRecord:
    soft = clip.soft
    if soft is None:
        return SClipRecord(invert(clip.matrix), clip.size)
    return SClipRecord(invert(clip.matrix), clip.size, picture, True, soft_step_ends(soft),
                       bool(soft.get("ExclusiveMask")))  # fmt: skip


def quad_vertices(matrix: Matrix, rect: tuple[float, float, float, float], uv: tuple[float, float, float, float],
                  colour: tuple[float, float, float, float]) -> np.ndarray:  # fmt: skip
    """Two triangles of a rectangle (x0, y0, x1, y1 in the widget's units) with its picture's part (u0, v0, u1, v1)."""
    x0, y0, x1, y1 = rect
    u0, v0, u1, v1 = uv
    corners = [
        (x0, y0, u0, v0),
        (x1, y0, u1, v0),
        (x1, y1, u1, v1),
        (x0, y0, u0, v0),
        (x1, y1, u1, v1),
        (x0, y1, u0, v1),
    ]
    out = np.empty((6, FLOATS), np.float32)
    for i, (x, y, u, v) in enumerate(corners):
        out[i, :2] = apply(matrix, x, y)
        out[i, 2:4] = (u, v)
        out[i, 4:] = colour
    return out


def nine_slices(item: SDrawItem) -> list[tuple[tuple, tuple]]:
    """The nine parts of a nine-slice picture: (rectangle in the widget's units, picture part). The border keeps its
    size on screen and the middle stretches, as the reference painter draws it (``uiedit.canvas``)."""
    width, height = item.size
    a, b, c, d, _, _ = item.matrix
    scale_x, scale_y = math.hypot(a, b) or 1e-9, math.hypot(c, d) or 1e-9
    shown_width, shown_height = width * scale_x, height * scale_y
    left, top, right, bottom = item.nine or (0.0, 0.0, 0.0, 0.0)
    border_left, border_right = min(left * width, shown_width / 2), min(right * width, shown_width / 2)
    border_top, border_bottom = min(top * height, shown_height / 2), min(bottom * height, shown_height / 2)
    xs = (0.0, border_left / scale_x, (shown_width - border_right) / scale_x, width)
    ys = (0.0, border_top / scale_y, (shown_height - border_bottom) / scale_y, height)
    us, vs = (0.0, left, 1.0 - right, 1.0), (0.0, top, 1.0 - bottom, 1.0)
    out = []
    for i in range(3):
        for j in range(3):
            if xs[i + 1] > xs[i] and ys[j + 1] > ys[j] and us[i + 1] > us[i] and vs[j + 1] > vs[j]:
                out.append(((xs[i], ys[j], xs[i + 1], ys[j + 1]), (us[i], vs[j], us[i + 1], vs[j + 1])))
    return out


class CBatcher:
    """The canvas that records batches (``ICanvas``); ``m_batches`` is what the GPU backend draws, in order."""

    def __init__(self) -> None:
        self.m_batches: list[SBatch] = []
        self._m_soft: tuple[SClipRecord, ...] = ()  # the soft masks of the item ``layered`` draws now

    def _clips(self, item: SDrawItem) -> tuple[SClipRecord, ...]:
        hard = tuple(clip_record(clip) for clip in item.clips if clip.soft is None)
        return (hard + self._m_soft)[:MAX_CLIPS]

    def _add(self, picture: SPicture | None, blend: int, clips: tuple[SClipRecord, ...], part: np.ndarray) -> None:
        last = self.m_batches[-1] if self.m_batches else None
        if last is not None and last.joins(picture, blend, clips):
            last.parts.append(part)
        else:
            self.m_batches.append(SBatch("quads", picture, blend, clips, [part]))

    def effected(self, picture: SPicture | None, fx: dict, seconds: float = 0.0) -> SPicture | None:
        """The picture with its effects run in linear light, as the reference backend runs them (float32 straight
        rgba, ``effects.apply_linear``)."""
        if picture is None or not fx:
            return picture
        step = round(seconds / effects.STEP_SECONDS) if effects.moving(fx) else 0
        made = effects.apply_linear(picture.rgba, fx, step * effects.STEP_SECONDS)
        return SPicture(f"{picture.key}|{sorted(fx.items())!r}|{step}|linear", made)

    def quad(self, item: SDrawItem, picture: SPicture | None) -> None:
        width, height = item.size
        if width <= 0 or height <= 0 or item.blend == NONE:
            return
        colour = linear_colour(item.color if picture is not None else missing_tint(item.color), item.alpha)
        clips = self._clips(item)
        if item.nine is not None and picture is not None:
            part = np.concatenate([quad_vertices(item.matrix, rect, uv, colour) for rect, uv in nine_slices(item)])
        else:
            uv_x, uv_y, uv_width, uv_height = item.uv_offset_scale
            uv = (uv_x, uv_y, uv_x + uv_width, uv_y + uv_height)
            part = quad_vertices(item.matrix, (0.0, 0.0, width, height), uv, colour)
        self._add(picture, item.blend, clips, part)

    def text(self, item: SDrawItem) -> None:
        if item.text:
            self.m_batches.append(SBatch("text", None, item.blend, self._clips(item), item=item))

    def outline(
        self, matrix: Matrix, size_px: tuple[float, float], color: tuple[int, int, int], width_px: float
    ) -> None:
        """Four thin quads along the box's edges (``width_px`` in the reference space)."""
        width, height = size_px
        colour = linear_colour(color, 1.0)
        half = width_px / 2
        corners = [apply(matrix, x, y) for x, y in ((0, 0), (width, 0), (width, height), (0, height))]
        parts = []
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1], strict=True):
            length = math.hypot(x1 - x0, y1 - y0) or 1e-9
            across_x, across_y = -(y1 - y0) / length * half, (x1 - x0) / length * half
            edge = (x1 - x0, y1 - y0, across_x * 2, across_y * 2, x0 - across_x, y0 - across_y)
            parts.append(quad_vertices(edge, (0.0, 0.0, 1.0, 1.0), (0.0, 0.0, 1.0, 1.0), colour))
        self._add(None, NORMAL, (), np.concatenate(parts))

    def layered(self, item: SDrawItem, masks: list[tuple[SClip, SPicture | None]],
                draw: Callable[[ICanvas], None]) -> None:  # fmt: skip
        """The soft masks become clip records of what ``draw`` adds: the shader multiplies them into its alpha."""
        outer = self._m_soft
        self._m_soft = outer + tuple(clip_record(clip, picture) for clip, picture in masks)
        try:
            draw(self)
        finally:
            self._m_soft = outer


def batch(frame_draw: Callable[[ICanvas], None]) -> list[SBatch]:
    """The batches of what ``frame_draw`` draws through a canvas (``uiedit.canvas.draw`` with its frame bound)."""
    batcher = CBatcher()
    frame_draw(batcher)
    return batcher.m_batches
