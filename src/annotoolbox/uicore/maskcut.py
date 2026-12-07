"""What of a draw item's masks cuts by shape, and so multiplies its alpha: the soft masks, the hard masks whose
picture is a shape, and the runs that add up. Start at ``masked``; both drawing backends take its answer
(docs/rendering/ui-117.md section 3, docs/ui/117/clipping-and-masks.md "Combining masks").
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import uvmap
from .drawlist import SClip, SDrawItem
from .interfaces import IPictureSource
from .matrices import Matrix
from .picturedecode import SPicture
from .uvmap import SUv

# a hard mask draws into the stencil buffer where its picture is not clear [I]: the shipped files give such masks
# circles, half circles and water outlines, which would do nothing if the whole quad passed (clipping-and-masks.md)
HARD_CUT = {"Enabled": True, "AlphaThreshold": 0.5, "AlphaGradient": 0.0}
SHAPE_SHARE = 0.05  # [I] the share of clear texels from which a hard mask's picture is a shape (not rounded corners)


def drawn_size(matrix: Matrix, size_px: tuple[float, float], zoom: float, uv: SUv = uvmap.WHOLE) -> tuple:
    """The device pixels a whole picture covers when a part ``uv`` of it fills a box placed by ``matrix`` at ``zoom``
    pixels per frame unit: what it is decoded for."""
    a, b, c, d, _, _ = matrix
    along, down = uvmap.span(uv.matrix)
    return (
        size_px[0] * math.hypot(a, b) * zoom / (along or 1.0),
        size_px[1] * math.hypot(c, d) * zoom / (down or 1.0),
    )


def is_shape(picture: SPicture) -> bool:
    """Whether a mask's picture cuts a shape: partly opaque, with more than ``SHAPE_SHARE`` of its texels clear."""
    alpha = picture.rgba[..., 3]
    clear = alpha < (0.5 if alpha.dtype == np.float32 else 128)
    return bool(SHAPE_SHARE < clear.mean() < 1.0)


def masked(item: SDrawItem, pictures: IPictureSource | None, zoom: float) -> tuple[SDrawItem, list]:
    """The item and the masks that multiply its alpha, each with its picture: the soft masks, and the hard masks
    whose picture is a shape (cut at half its alpha); the other hard masks stay rectangle clips. A run that adds up
    comes with one picture per piece (None: the piece's rectangle)."""
    kept, masks = [], []
    for clip in item.clips:
        if clip.pieces:  # a run that adds up: each piece cut by its own shape, a plain one by its rectangle
            made = [_hard_mask(piece, pictures, zoom) for piece in clip.pieces]
            pieces = tuple(replace(piece, soft=HARD_CUT) for piece, _ in made)
            clip = replace(clip, soft=HARD_CUT, pieces=pieces)
            picture = tuple(own if own is not None and is_shape(own) else None for _, own in made)
        else:
            clip, picture = _hard_mask(clip, pictures, zoom)
        kept.append(clip)
        if clip.soft is not None:
            masks.append((clip, picture))
    return replace(item, clips=kept) if masks else item, masks


def _hard_mask(clip: SClip, pictures: IPictureSource | None, zoom: float) -> tuple[SClip, SPicture | None]:
    """A mask with its picture; a hard one whose picture is a shape is cut at its alpha."""
    size = drawn_size(clip.matrix, clip.size, zoom)
    picture = pictures.get(clip.picture, size) if pictures is not None else None
    if clip.soft is None and picture is not None and is_shape(picture):
        clip = replace(clip, soft=HARD_CUT)
    return clip, picture
