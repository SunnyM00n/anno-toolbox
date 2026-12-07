"""A texture decoded to the RGBA a drawing backend takes, at the stored level the drawn size asks for.

``decode(tree, key, path, level)`` reads one game file; ``size_level`` is the step a drawn size falls into. Who finds
the path of a picture's name is the engine's (``uiengine.pictures``). Needs numpy (the ``desktop`` extra).
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass

import numpy as np

from ..models.textures import ddsdecode

MAX_SIDE = 2048  # a picture larger than this is read at a smaller level
MISSING = (90, 90, 110)  # a picture the game does not have: a flat stand-in


def missing_tint(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """The colour a box without a picture is drawn in: its tint times the stand-in grey (``MISSING``)."""
    red, green, blue = (tint * grey // 255 for tint, grey in zip(color, MISSING, strict=True))
    return red, green, blue


@dataclass
class SPicture:
    key: str  # the name and the size level it was decoded at: what a drawing backend keeps its own copies by
    rgba: np.ndarray  # (height, width, 4) uint8

    @property
    def width(self) -> int:
        return int(self.rgba.shape[1])

    @property
    def height(self) -> int:
        return int(self.rgba.shape[0])


def size_level(size_px) -> int:
    """The size a picture is drawn at as a power-of-two step (0: up to 1 pixel, 7: 65 to 128): pictures drawn at
    sizes of one step are decoded at the same stored level, a larger step is decoded again."""
    want = max(float(size_px[0]), float(size_px[1]), 1.0)
    return (math.ceil(want) - 1).bit_length()


def decode(tree, name: str, path: str, level: int) -> SPicture | None:
    """The file ``path`` of ``tree`` as ``name``'s picture, None where it cannot be read. A DDS gives the stored level
    that covers every size of the step ``level`` (the kept picture serves them all); a PNG, TGA or JPEG file the whole
    picture."""
    key = f"{name}@{level}"
    if not path.endswith(".dds"):
        return _decode_plain(tree, key, path)
    try:
        dds = ddsdecode.CDdsFile(tree.read(path))
        mip = 0
        want = float(1 << level)
        while mip + 1 < dds.m_info.mips:
            smaller_covers = max(dds.size_of(mip + 1)) >= want
            if not (smaller_covers or max(dds.size_of(mip)) > MAX_SIDE):
                break
            mip += 1
        return SPicture(key, np.ascontiguousarray(dds.level(mip)))
    except (ddsdecode.CUnsupportedDds, ValueError, IndexError, OSError):
        return None


def _decode_plain(tree, key: str, path: str) -> SPicture | None:
    """A PNG, TGA or JPEG file (needs Pillow, an optional extra)."""
    try:
        from PIL import Image

        with Image.open(io.BytesIO(tree.read(path))) as image:
            return SPicture(key, np.ascontiguousarray(np.asarray(image.convert("RGBA"), dtype=np.uint8)))
    except (ImportError, OSError, ValueError):
        return None
