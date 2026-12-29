"""The head of a picture file (DDS, PNG, TGA) without its pixels: size, texel format, faces, colour space and whether
the format keeps an alpha. ``read_head(data, suffix)`` is the entry; ``CImageHeadError`` its error. The texture intake
compares an original's head with its replacement's (docs/texture-intake.md "The checks").
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

PNG_SIGNATURE = bytes((0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A))
DDS_FULL_ALPHA = frozenset({"DXT3", "DXT5", "BC7", "RGBA8", "BGRA8", "RGBA16", "RGBA16F", "RGBA32F", "A8"})
DDPF_ALPHAPIXELS = 0x1  # a legacy uncompressed layout with an alpha mask
PNG_ALPHA_TYPES = (4, 6)  # grey and colour with alpha; a ``tRNS`` chunk gives the others one
TGA_TYPES = (1, 2, 3, 9, 10, 11)  # colour-mapped, true colour, grey; plain and run-length
SUFFIX_KINDS = {".dds": "dds", ".png": "png", ".tga": "tga"}


class CImageHeadError(ValueError):
    """A picture whose head does not read: too short, a wrong signature, a format nothing here knows."""


@dataclass(frozen=True)
class SImageHead:
    """What a picture file's head says. ``texel_format`` is ``ddsdecode``'s kind for a DDS (``DXT5``, ``BC7``,
    ``32-bit``), ``png<colour type>`` or ``tga<bits>`` otherwise; ``has_alpha``: the format keeps a full alpha."""

    kind: str
    width_px: int
    height_px: int
    texel_format: str
    faces: int = 1
    is_srgb: bool = False
    has_alpha: bool = False
    is_block_compressed: bool = False

    @property
    def size_px(self) -> tuple[int, int]:
        return self.width_px, self.height_px


def kind_of(path: str) -> str | None:
    """The picture kind (``dds``, ``png``, ``tga``) a path's suffix names, None for another file."""
    dot = path.rfind(".")
    return SUFFIX_KINDS.get(path[dot:].lower()) if dot >= 0 else None


def read_head(data: bytes, kind: str) -> SImageHead:
    """The head of ``data``, a picture of ``kind`` (``dds``, ``png``, ``tga``); ``CImageHeadError`` when it does not
    read as one."""
    readers = {"dds": _dds_head, "png": _png_head, "tga": _tga_head}
    if kind not in readers:
        raise CImageHeadError(f"not a picture kind read here: {kind!r}")
    return readers[kind](data)


def _dds_head(data: bytes) -> SImageHead:
    # numpy: an optional extra, needed only for a DDS. The one upward import left: ddsdecode is a format reader that
    # still lies in models/textures (it belongs in formats/ too).
    from ..models.textures import ddsdecode

    try:
        dds = ddsdecode.CDdsFile(data)
    except ddsdecode.CUnsupportedDds as error:
        raise CImageHeadError(f"DDS: {error}") from error
    info = dds.m_info
    pixel_flags = struct.unpack_from("<I", data, 80)[0]  # pattern: ok (CDdsFile read the 128-byte head above)
    is_legacy_alpha = info.format.endswith("-bit") and bool(pixel_flags & DDPF_ALPHAPIXELS)
    return SImageHead(
        "dds",
        info.width_px,
        info.height_px,
        info.format,
        info.faces,
        info.is_srgb,
        info.format in DDS_FULL_ALPHA or is_legacy_alpha,
        info.format in ddsdecode.BLOCKS,
    )


def _png_head(data: bytes) -> SImageHead:
    if len(data) < 33 or data[:8] != PNG_SIGNATURE or data[12:16] != b"IHDR":
        raise CImageHeadError("PNG: no signature or no IHDR chunk")
    width_px, height_px = struct.unpack_from(">II", data, 16)  # pattern: ok (33 bytes checked above)
    color_type = data[25]
    if not width_px or not height_px:
        raise CImageHeadError("PNG: a side of 0")
    return SImageHead(
        "png", width_px, height_px, f"png{color_type}", has_alpha=color_type in PNG_ALPHA_TYPES or _has_trns(data)
    )


def _has_trns(data: bytes) -> bool:
    """Whether a PNG has a ``tRNS`` chunk before its pixels (a transparent colour or palette entries)."""
    position = 8
    while position + 8 <= len(data):
        length, chunk = struct.unpack_from(">I4s", data, position)  # pattern: ok (the loop tests 8 bytes are left)
        if chunk == b"tRNS":
            return True
        if chunk in (b"IDAT", b"IEND"):
            return False
        position += 12 + length
    return False


def _tga_head(data: bytes) -> SImageHead:
    if len(data) < 18 or data[2] not in TGA_TYPES:
        raise CImageHeadError("TGA: too short or not an image type read here")
    width_px, height_px = struct.unpack_from("<HH", data, 12)  # pattern: ok (18 bytes checked above)
    bits, descriptor = data[16], data[17]
    if not width_px or not height_px:
        raise CImageHeadError("TGA: a side of 0")
    return SImageHead("tga", width_px, height_px, f"tga{bits}", has_alpha=bits == 32 or bool(descriptor & 0x0F))
