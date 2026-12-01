"""Text drawn from its glyph curves as the game's text shader draws it: each glyph's quadratic curves evaluated per
pixel (a ray along each axis, weighted by how near the curves pass), here for a whole pixel grid at once in numpy.

``CGlyphFace(font)`` holds one glyph data file (``formats.slugread``); ``cover(face, glyph, xs, ys, pixels_per_em)`` is one
glyph's coverage at em points and ``run(face, text, pixels_per_em, origin)`` a line's coverage on a pixel grid. The rule is
``slugread.coverage`` (the shader's ``RenderGlyph``); docs/formats/slug-font-format.md the data. Measuring a text is
``textmetrics``: this module draws a line where the layout put it, with the glyphs the measure took.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..formats import slugread
from . import textmetrics

CHUNK = 1 << 21  # pixel x curve pairs evaluated at once: bounds the memory of a large glyph
_TINY = 1 / 65536


@dataclass(frozen=True)
class SRun:
    """A line's coverage: ``cover`` ``(h, w)`` 0..1 whose pixel (0, 0) starts at ``left``, ``top`` of the grid."""

    cover: np.ndarray
    left: int
    top: int


class CGlyphFace(textmetrics.CGlyphFace):
    """One glyph data file that measures and draws: the measure's glyph runs (``textmetrics.CGlyphFace``), so a line is
    drawn with the glyphs, kerning and ligatures it was measured with. The textures are read from the file's own
    bytes when a glyph is first drawn (a measure needs none), and each glyph's curves are kept once asked for."""

    def __init__(self, font: slugread.SSlugFile) -> None:
        super().__init__(font)
        self._m_textures: tuple[np.ndarray, np.ndarray, int, int] | None = None
        self._m_outlines: dict[int, tuple[slugread.SGlyphRecord, np.ndarray]] = {}

    def _read_textures(self) -> tuple[np.ndarray, np.ndarray, int, int]:
        """The curve and band textures as arrays with their widths, read once (``slugread.with_textures``)."""
        if self._m_textures is None:
            font = slugread.with_textures(self.m_font)
            self._m_textures = (np.asarray(font.curves.values, np.float32).reshape(-1, 4),
                                np.asarray(font.bands.values, np.int64).reshape(-1, 2),
                                font.curves.width, font.bands.width)  # fmt: skip
        return self._m_textures

    def curves(self, number: int) -> tuple[slugread.SGlyphRecord, np.ndarray]:
        """A glyph's record and its curves ``(n, 6)`` in em: every curve any of its bands lists, once."""
        kept = self._m_outlines.get(number)
        if kept is None:
            record = slugread.record(self.m_font, number)
            kept = self._m_outlines[number] = (record, self._gather(record))
        return kept

    def _gather(self, record: slugread.SGlyphRecord) -> np.ndarray:
        if not record.counts[0] or not record.counts[1]:
            return np.zeros((0, 6), np.float32)
        curves, bands, curves_width, bands_width = self._read_textures()
        start = record.location[1] * bands_width + record.location[0]
        found: set[int] = set()
        for texel in range(record.counts[0] + record.counts[1]):
            count, offset = bands[start + texel]
            entries = bands[start + offset : start + offset + count]
            found.update(int(y) * curves_width + int(x) for x, y in entries)
        texels = np.array(sorted(found), np.int64)
        return np.concatenate([curves[texels], curves[texels + 1, :2]], axis=1)


def _axis(points: np.ndarray, axis: int, pixels_per_em: float) -> tuple[np.ndarray, np.ndarray]:
    """The shader's coverage and weight along one axis: a ray through each pixel crossing the curves; ``points`` are
    the curves relative to each pixel ``(m, n, 6)``; axis 1 is the horizontal ray, axis 0 the vertical one."""
    other = 1 - axis
    first, control, end = points[..., axis], points[..., 2 + axis], points[..., 4 + axis]
    shift = (first < 0).astype(np.int64) | ((control < 0).astype(np.int64) << 1) | ((end < 0).astype(np.int64) << 2)
    code = (0x2E74 >> shift) & 0x0101
    a_axis, b_axis = first - 2 * control + end, first - control
    a_other, b_other = (
        points[..., other] - 2 * points[..., 2 + other] + points[..., 4 + other],
        (points[..., other] - points[..., 2 + other]),
    )
    flat = np.abs(a_axis) < _TINY
    root = np.sqrt(np.maximum(b_axis * b_axis - a_axis * first, 0.0))
    safe_a = np.where(flat, 1.0, a_axis)
    linear = np.where(b_axis != 0, first * 0.5 / np.where(b_axis != 0, b_axis, 1.0), 0.0)
    t1 = np.where(flat, linear, (b_axis - root) / safe_a)
    t2 = np.where(flat, linear, (b_axis + root) / safe_a)
    sign = 1.0 if axis == 1 else -1.0
    cover = np.zeros(points.shape[:2], np.float32)
    weight = np.zeros(points.shape[:2], np.float32)
    for t, bit, side in ((t1, 1, 1.0), (t2, 0x100, -1.0)):
        crossing = ((a_other * t - b_other * 2) * t + points[..., other]) * pixels_per_em
        hit = (code & bit) != 0
        cover += np.where(hit, side * sign * np.clip(crossing + 0.5, 0.0, 1.0), 0.0)
        weight = np.maximum(weight, np.where(hit, np.clip(1.0 - np.abs(crossing) * 2.0, 0.0, 1.0), 0.0))
    return cover.sum(axis=1), weight.max(axis=1, initial=0.0)


def cover(
    face: CGlyphFace, number: int, xs: np.ndarray, ys: np.ndarray, pixels_per_em: tuple[float, float]
) -> np.ndarray:
    """Glyph ``number``'s coverage at the em points (``xs``, ``ys``, flat arrays), 0 to 1, for ``pixels_per_em`` pixels per em
    across and down; the bands only speed the shader up, so every curve of the glyph is read."""
    _record, curves = face.curves(number)
    out = np.zeros(xs.shape, np.float32)
    if not len(curves) or not xs.size:
        return out
    step = max(1, CHUNK // len(curves))
    for at in range(0, xs.size, step):
        px, py = xs[at : at + step, None], ys[at : at + step, None]
        points = np.stack([curves[None, :, i] - (px if i % 2 == 0 else py) for i in range(6)], axis=-1)
        x_cover, x_weight = _axis(points, 1, pixels_per_em[0])
        y_cover, y_weight = _axis(points, 0, pixels_per_em[1])
        blended = np.abs(x_cover * x_weight + y_cover * y_weight) / np.maximum(x_weight + y_weight, _TINY)
        out[at : at + step] = np.clip(np.maximum(blended, np.minimum(np.abs(x_cover), np.abs(y_cover))), 0.0, 1.0)
    return out


def grow(values: np.ndarray, radius_px: float) -> np.ndarray:
    """The largest value within a disc of ``radius_px`` round each pixel of ``values`` ``(h, w)``, the same size (a
    pixel past the edge counts as 0 or False)."""
    out = values.copy()
    height, width = values.shape
    reach = math.ceil(max(radius_px, 0.0))
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            if 0 < dx * dx + dy * dy <= radius_px * radius_px:
                target = out[max(dy, 0) : height + min(dy, 0), max(dx, 0) : width + min(dx, 0)]
                source = values[max(-dy, 0) : height + min(-dy, 0), max(-dx, 0) : width + min(-dx, 0)]
                np.maximum(target, source, out=target)
    return out


def dilate(found: SRun, radius_px: float) -> SRun:
    """A run grown by ``radius_px`` all round (``grow``): a text style's outline [I], since how the game widens a glyph
    for its outline was not read."""
    reach = math.ceil(max(radius_px, 0.0))
    if reach == 0:
        return found
    return SRun(grow(np.pad(found.cover, reach), radius_px), found.left - reach, found.top - reach)


def run(face: CGlyphFace, text: str, pixels_per_em: tuple[float, float], origin: tuple[float, float],
        is_tabular: bool = False, has_ligatures: bool = True) -> SRun | None:  # fmt: skip
    """One line's coverage on a pixel grid: its baseline starts at ``origin`` (grid pixels, y down) and the glyphs the
    measure takes (``CGlyphFace.glyphs``) stand by their advances and kerning; overlapping glyphs blend as two draws
    over each other do."""
    placed, pen, before = [], 0.0, -1
    for number in face.glyphs(text, is_tabular, has_ligatures):
        pen += face.kerning(before, number) if before >= 0 else 0.0
        record, _curves = face.curves(number)
        x0, y0, x1, y1 = record.box
        if x1 > x0 and y1 > y0:
            placed.append((number, pen, record.box))
        pen += record.advance
        before = number
    if not placed:
        return None
    left = math.floor(origin[0] + min(pen_x + box[0] for _n, pen_x, box in placed) * pixels_per_em[0])
    right = math.ceil(origin[0] + max(pen_x + box[2] for _n, pen_x, box in placed) * pixels_per_em[0])
    top = math.floor(origin[1] - max(box[3] for _n, _x, box in placed) * pixels_per_em[1])
    bottom = math.ceil(origin[1] - min(box[1] for _n, _x, box in placed) * pixels_per_em[1])
    canvas = np.zeros((max(1, bottom - top), max(1, right - left)), np.float32)
    for number, pen_x, (x0, y0, x1, y1) in placed:
        columns = np.arange(
            math.floor(origin[0] + (pen_x + x0) * pixels_per_em[0]),
            math.ceil(origin[0] + (pen_x + x1) * pixels_per_em[0]),
        )
        rows = np.arange(math.floor(origin[1] - y1 * pixels_per_em[1]), math.ceil(origin[1] - y0 * pixels_per_em[1]))
        if not columns.size or not rows.size:
            continue
        grid_x, grid_y = np.meshgrid(
            (columns + 0.5 - origin[0]) / pixels_per_em[0] - pen_x, (origin[1] - rows - 0.5) / pixels_per_em[1]
        )
        glyph = cover(face, number, grid_x.ravel(), grid_y.ravel(), pixels_per_em).reshape(grid_x.shape)
        window = canvas[rows[0] - top : rows[-1] - top + 1, columns[0] - left : columns[-1] - left + 1]
        window[...] = 1.0 - (1.0 - window) * (1.0 - glyph)
    return SRun(canvas, left, top)
