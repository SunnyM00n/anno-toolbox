"""Deep zoom of the preview: past ``MAX_SIDE_PX`` only the part in view is drawn, at the screen's pixels.

``region_for`` picks the part and its size, ``region_frame`` is a frame holding just it, which every backend draws as
any other frame. docs/apps/ui-editor.md "The preview".
"""

from __future__ import annotations

import math
from dataclasses import replace

from .drawlist import SFrame
from .matrices import Bounds, Matrix, bounds

MAX_SIDE_PX = 4096  # [I] the largest side of a preview picture: a closer zoom enlarges it (memory and time)
MARGIN = 0.25  # [I] the share of the view drawn past it on each side, so a short pan keeps the sharp picture
MAX_PIXELS = 12_000_000  # [I] the most pixels of one part's picture (48 MB as 8-bit rgba)


def is_capped(frame_size: tuple[float, float], zoom: float) -> bool:
    """Whether a picture of the whole frame at ``zoom`` would have to be shrunk (``previewdraw.picture_size``)."""
    return max(frame_size) * zoom > MAX_SIDE_PX


def region_for(frame_size: tuple[float, float], view: Bounds, zoom: float) -> tuple[Bounds, tuple[int, int]] | None:
    """The part of the frame to draw for the view ``view`` at ``zoom`` device pixels a unit, with its picture's size:
    the view and ``MARGIN`` round it inside the frame, on whole pixels, within ``MAX_SIDE_PX`` and ``MAX_PIXELS``
    (the margin goes first). None where the view shows nothing of the frame."""
    left, top = max(view[0], 0.0), max(view[1], 0.0)
    right, bottom = min(view[2], frame_size[0]), min(view[3], frame_size[1])
    if right <= left or bottom <= top or zoom <= 0:
        return None
    for margin in (MARGIN, 0.0):
        pad_x, pad_y = (right - left) * margin, (bottom - top) * margin
        first_x = math.floor(max(left - pad_x, 0.0) * zoom)
        first_y = math.floor(max(top - pad_y, 0.0) * zoom)
        width = math.ceil(min(right + pad_x, frame_size[0]) * zoom) - first_x
        height = math.ceil(min(bottom + pad_y, frame_size[1]) * zoom) - first_y
        if max(width, height) <= MAX_SIDE_PX and width * height <= MAX_PIXELS:
            break
    region = (first_x / zoom, first_y / zoom, (first_x + width) / zoom, (first_y + height) / zoom)
    shrink = min(1.0, MAX_SIDE_PX / max(width, height), math.sqrt(MAX_PIXELS / (width * height)))
    return region, (max(1, round(width * shrink)), max(1, round(height * shrink)))


def covers(region: Bounds, frame_size: tuple[float, float], view: Bounds) -> bool:
    """Whether a drawn part still holds everything of the frame the view shows."""
    return (
        region[0] <= max(view[0], 0.0) + 1e-6
        and region[1] <= max(view[1], 0.0) + 1e-6
        and region[2] >= min(view[2], frame_size[0]) - 1e-6
        and region[3] >= min(view[3], frame_size[1]) - 1e-6
    )


def region_frame(frame: SFrame, region: Bounds) -> SFrame:
    """``frame``'s part ``region`` as a frame of its own: the items that reach it, moved to its corner with their
    masks."""
    left, top, right, bottom = region

    def moved(matrix: Matrix) -> Matrix:
        return (*matrix[:4], matrix[4] - left, matrix[5] - top)

    items = []
    for item in frame.items:
        x0, y0, x1, y1 = bounds(item.matrix, *item.size)
        # a text may reach past its box (outline, overflow, shadow): the pad the GPU backend's text pictures take
        pad = max(item.size) if item.kind == "text" else 0.0
        if x1 + pad < left or y1 + pad < top or x0 - pad > right or y0 - pad > bottom:
            continue
        clips = [
            replace(clip, matrix=moved(clip.matrix),
                    pieces=tuple(replace(piece, matrix=moved(piece.matrix)) for piece in clip.pieces))
            for clip in item.clips
        ]  # fmt: skip
        items.append(replace(item, matrix=moved(item.matrix), clips=clips))
    return SFrame((right - left, bottom - top), items)
