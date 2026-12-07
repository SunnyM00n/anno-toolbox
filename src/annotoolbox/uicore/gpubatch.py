"""A placed frame as GPU batches: the drawing backend's calls (``interfaces.ICanvas``) turned into vertex runs by the
game's pixel rule, for the interactive backend on the GPU (docs/ui/phoenix-engine.md section 3.2).

``CBatcher`` is the canvas: each quad becomes two triangles in the reference space with its tint in linear light,
multiplied by its alpha (the UI target holds premultiplied colour), nine-slice pictures nine quads (``uvmap.parts``), and the masks over
it clip records. A job joins the batch before it when the picture, the blend and the clips agree (the game's batcher
merges with the last batch only). A text is a job of its own for the backend. docs/rendering/ui-117.md sections 2, 3.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import cast

import numpy as np

from . import lightspace, uvmap
from .drawlist import EBlend, SClip, SDrawItem
from .interfaces import ICanvas, IEffects
from .matrices import IDENTITY, TINY, Bounds, Matrix, apply, invert
from .picturedecode import SPicture, missing_tint
from .uvmap import SUv

FLOATS = 8  # per vertex: x, y in the reference space, u, v, then the premultiplied colour r, g, b, a in linear light
MAX_CLIPS = 8  # the game's draw call holds up to eight mask records; further ones are left out [I]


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
    union: int = 0  # records of one run that adds up share a number above 0: the largest coverage counts
    uv: SUv = uvmap.WHOLE  # the mask picture's part and what lies past its edge

    @property
    def key(self) -> tuple:
        return (self.inverse, self.size, self.picture.key if self.picture is not None else None, self.is_soft,
                self.step, self.is_exclusive, self.union, self.uv)  # fmt: skip


@dataclass
class SBatch:
    """One draw call: ``kind`` "quads" (``vertices``, FLOATS per vertex, three per triangle) or "text" (``item``,
    drawn by the backend's text path), its picture (None: the vertex colour alone), its blend and its clips."""

    kind: str
    picture: SPicture | None = None
    blend: EBlend = EBlend.NORMAL
    clips: tuple[SClipRecord, ...] = ()
    parts: list[np.ndarray] = field(default_factory=list)
    item: SDrawItem | None = None
    address: int = uvmap.CLAMP  # what lies past the picture's edge (``uvmap``)

    @property
    def vertices(self) -> np.ndarray:
        return np.concatenate(self.parts) if self.parts else np.zeros((0, FLOATS), np.float32)

    def joins(self, picture: SPicture | None, blend: EBlend, clips: tuple[SClipRecord, ...], address: int) -> bool:
        same_picture = (picture.key if picture is not None else None) == (
            self.picture.key if self.picture is not None else None
        )
        is_same = same_picture and address == self.address and blend == self.blend
        return self.kind == "quads" and is_same and _keys(clips) == _keys(self.clips)


def _keys(clips: tuple[SClipRecord, ...]) -> tuple:
    return tuple(clip.key for clip in clips)


def linear_color(color: tuple[int, int, int], alpha: float) -> tuple[float, float, float, float]:
    """A tint in linear light, multiplied by its alpha (the vertex colour of the game's shader)."""
    alpha = max(0.0, min(1.0, float(alpha)))
    rgb = lightspace.tint(color)
    return (float(rgb[0]) * alpha, float(rgb[1]) * alpha, float(rgb[2]) * alpha, alpha)


def clip_record(clip: SClip, effects: IEffects, picture: SPicture | None = None) -> SClipRecord:
    soft = clip.soft
    if soft is None:
        return SClipRecord(invert(clip.matrix), clip.size)
    return SClipRecord(invert(clip.matrix), clip.size, picture, True, effects.soft_ends(soft),
                       bool(soft.get("ExclusiveMask")), uv=clip.uv)  # fmt: skip


def quad_vertices(matrix: Matrix, rect: Bounds, uv: Matrix,
                  color: tuple[float, float, float, float]) -> np.ndarray:  # fmt: skip
    """Two triangles of a rectangle in the widget's units; ``uv`` takes a place in it (0..1) to the
    picture's texture coordinate."""
    x0, y0, x1, y1 = rect
    corners = [(x0, y0, 0, 0), (x1, y0, 1, 0), (x1, y1, 1, 1), (x0, y0, 0, 0), (x1, y1, 1, 1), (x0, y1, 0, 1)]
    out = np.empty((6, FLOATS), np.float32)
    for i, (x, y, along, down) in enumerate(corners):
        out[i, :2] = apply(matrix, x, y)
        out[i, 2:4] = apply(uv, along, down)
        out[i, 4:] = color
    return out


class CBatcher:
    """The canvas that records batches (``ICanvas``); ``m_batches`` is what the GPU backend draws, in order."""

    def __init__(self, effects: IEffects) -> None:
        self.m_effects = effects
        self.m_batches: list[SBatch] = []
        self._m_soft: tuple[SClipRecord, ...] = ()  # the soft masks of the item ``layered`` draws now

    def _clips(self, item: SDrawItem) -> tuple[SClipRecord, ...]:
        hard = tuple(clip_record(clip, self.m_effects) for clip in item.clips if clip.soft is None)
        return (hard + self._m_soft)[:MAX_CLIPS]

    def _add(self, picture: SPicture | None, blend: EBlend, clips: tuple[SClipRecord, ...], part: np.ndarray,
             address: int = uvmap.CLAMP) -> None:  # fmt: skip
        last = self.m_batches[-1] if self.m_batches else None
        if last is not None and last.joins(picture, blend, clips, address):
            last.parts.append(part)
        else:
            self.m_batches.append(SBatch("quads", picture, blend, clips, [part], address=address))

    def effected(self, picture: SPicture | None, fx: dict, seconds: float = 0.0) -> SPicture | None:
        """The picture with its effects run in linear light, as the reference backend runs them (float32 straight
        rgba, ``IEffects.apply_linear``)."""
        if picture is None or not fx:
            return picture
        effects = self.m_effects
        step = round(seconds / effects.STEP_SECONDS) if effects.moving(fx) else 0
        made = effects.apply_linear(picture.rgba, fx, step * effects.STEP_SECONDS)
        return SPicture(f"{picture.key}|{sorted(fx.items())!r}|{step}|linear", made)

    def quad(self, item: SDrawItem, picture: SPicture | None) -> None:
        width, height = item.size
        if width <= 0 or height <= 0 or item.blend == EBlend.NONE:
            return
        color = linear_color(item.color if picture is not None else missing_tint(item.color), item.alpha)
        nine = item.nine if picture is not None else None
        quads = uvmap.parts(item.size, item.matrix, nine, item.uv)
        part = np.concatenate([quad_vertices(item.matrix, rect, uv, color) for rect, uv in quads])
        has_picture = picture is not None
        self._add(picture, item.blend, self._clips(item), part, item.uv.address if has_picture else uvmap.CLAMP)

    def text(self, item: SDrawItem) -> None:
        if item.text:
            self.m_batches.append(SBatch("text", None, item.blend, self._clips(item), item=item))

    def outline(
        self, matrix: Matrix, size_px: tuple[float, float], color: tuple[int, int, int], width_px: float
    ) -> None:
        """Four thin quads along the box's edges (``width_px`` in the reference space)."""
        width, height = size_px
        linear = linear_color(color, 1.0)
        half = width_px / 2
        corners = [apply(matrix, x, y) for x, y in ((0, 0), (width, 0), (width, height), (0, height))]
        parts = []
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1], strict=True):
            length = math.hypot(x1 - x0, y1 - y0) or TINY
            across_x, across_y = -(y1 - y0) / length * half, (x1 - x0) / length * half
            edge = (x1 - x0, y1 - y0, across_x * 2, across_y * 2, x0 - across_x, y0 - across_y)
            parts.append(quad_vertices(edge, (0.0, 0.0, 1.0, 1.0), IDENTITY, linear))
        self._add(None, EBlend.NORMAL, (), np.concatenate(parts))

    def layered(self, item: SDrawItem, masks: list[tuple[SClip, SPicture | None]],
                draw: Callable[[ICanvas], None]) -> None:  # fmt: skip
        """The soft masks become clip records of what ``draw`` adds: the shader multiplies them into its alpha."""
        outer = self._m_soft
        records: list[SClipRecord] = []
        for number, (clip, picture) in enumerate(masks, 1):
            if clip.pieces:
                records += [
                    replace(clip_record(piece, self.m_effects, own), union=number)
                    for piece, own in zip(clip.pieces, cast("tuple", picture), strict=True)
                ]
            else:
                records.append(clip_record(clip, self.m_effects, picture))
        self._m_soft = outer + tuple(records)
        try:
            draw(self)
        finally:
            self._m_soft = outer


def batch(frame_draw: Callable[[ICanvas], None], effects: IEffects) -> list[SBatch]:
    """The batches of what ``frame_draw`` draws through a canvas (the editor's drawing of a frame, its frame bound),
    with the engine's effects."""
    batcher = CBatcher(effects)
    frame_draw(batcher)
    return batcher.m_batches
