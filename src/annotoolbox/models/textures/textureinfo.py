"""A texture file's pixels and facts without a window: the levels and faces of a DDS or a picture, a cube as a cross,
one channel over a checkerboard, and the rows of the properties panel.

``level_pixels(request, mip)`` and ``picture_pixels(data)`` decode, ``channel_image(pixels, channel)`` picks what to
show, ``describe(data)`` gives the facts. The viewer's texture view and the model viewers use them. Anno's channel
uses (a normal map's alpha is gloss): docs/engine-notes.md.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np

from ...infra.i18n import tr
from .ddsdecode import CDdsFile, CUnsupportedDds
from .mipchain import exposed_srgb8

CHANNELS = ("RGBA", "RGB", "R", "G", "B", "A")
CHECKER = 8  # pixels per square of the transparency checkerboard
# where each face of a cube (DDS order: +X, -X, +Y, -Y, +Z, -Z) sits in a cross of 4 x 3 squares (column, row)
CROSS = ((2, 1), (0, 1), (1, 0), (1, 2), (1, 1), (3, 1))
PREVIEW_PX = 512  # the longest side of the small level shown while the full one decodes


def cube_cross(faces: list[np.ndarray]) -> np.ndarray:
    """A cube's six faces (h, w, 4) laid out as a cross; the squares without a face are transparent."""
    height, width = faces[0].shape[:2]
    out = np.zeros((3 * height, 4 * width, 4), faces[0].dtype)
    for face, (col, row) in zip(faces, CROSS, strict=True):
        out[row * height : (row + 1) * height, col * width : (col + 1) * width] = face
    return out


def channel_image(pixels: np.ndarray, channel: str) -> np.ndarray:
    """``px`` (h, w, 4 uint8) as the RGB picture of one channel choice: the colour over a checkerboard by its alpha
    (``RGBA``), the colour alone (``RGB``), or one channel as grey."""
    if channel in ("R", "G", "B", "A"):
        grey = pixels[..., "RGBA".index(channel)]
        return np.repeat(grey[..., None], 3, axis=2)
    if channel == "RGB":
        return pixels[..., :3].copy()
    alpha_bytes = pixels[..., 3:4]
    if alpha_bytes.min() == 255:  # opaque: the board shows nowhere
        return pixels[..., :3].copy()
    h, w = pixels.shape[:2]
    side = 2 * CHECKER
    square = (np.arange(side) // CHECKER)[:, None] + (np.arange(side) // CHECKER)[None, :]
    board = np.tile(np.where(square % 2 == 0, 200, 150).astype(np.float32), (-(-h // side), -(-w // side)))
    alpha = alpha_bytes.astype(np.float32) / 255.0
    return (pixels[..., :3] * alpha + board[:h, :w, None] * (1 - alpha) + 0.5).astype(np.uint8)


@dataclass(frozen=True)
class SLevelRequest:
    """What the decode needs, read off the widgets on the window's thread: the worker touches no widget."""

    dds: CDdsFile
    face: int
    is_cross_layout: bool
    exposure_ev: float | None  # None: not an HDR texture


def level_pixels(request: SLevelRequest, mip: int) -> np.ndarray:
    """The level ``mip`` of the request: one face or, as a cross, the six faces of the cube ``face`` is in; an HDR
    texture at its exposure."""
    faces = (
        range(request.face - request.face % 6, request.face - request.face % 6 + 6)
        if request.is_cross_layout
        else (request.face,)
    )
    if request.exposure_ev is not None:
        pictures = [exposed_srgb8(request.dds.level_float(mip, index), request.exposure_ev) for index in faces]
    else:
        pictures = [request.dds.level(mip, index) for index in faces]
    return cube_cross(pictures) if len(pictures) == 6 else pictures[0]


def preview_level(dds: CDdsFile, mip: int) -> int | None:
    """The first level after ``mip`` of at most ``PREVIEW_PX`` on its longest side, or None when ``mip`` is that
    small already or the file has no such level."""
    if max(dds.size_of(mip)) <= PREVIEW_PX:
        return None
    return next((level for level in range(mip + 1, dds.m_info.mips) if max(dds.size_of(level)) <= PREVIEW_PX), None)


def picture_pixels(data: bytes) -> np.ndarray:
    """A PNG, TGA or JPEG as ``(height, width, 4)`` uint8; ``OSError`` or ``ValueError`` when no decoder reads it."""
    from PIL import Image

    return np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))


def describe(data: bytes) -> list[tuple[str, str]]:
    """The facts of a texture file for the property panel."""
    if data[:4] == b"DDS ":
        try:
            dds_info = CDdsFile(data).m_info
        except CUnsupportedDds as exc:
            return [(tr("viewer.format"), tr("viewer.dds_not_read", error=exc))]
        rows = [
            (tr("viewer.format"), f"DDS {dds_info.format}" + (" (sRGB)" if dds_info.is_srgb else "")),
            (tr("viewer.size"), f"{dds_info.width_px} x {dds_info.height_px}"),
        ]
        rows += [(tr("viewer.mip_levels"), str(dds_info.mips)), (tr("viewer.faces"), str(dds_info.faces))]
        return rows
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(data))
    except (OSError, ValueError) as exc:  # no picture the decoders read (an empty file, a format they lack)
        return [(tr("viewer.format"), str(exc))]
    return [
        (tr("viewer.format"), f"{image.format} {image.mode}"),
        (tr("viewer.size"), f"{image.width} x {image.height}"),
    ]
