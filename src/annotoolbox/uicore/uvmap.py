"""Which part of its picture a widget shows, the one rule both drawing backends take: a scale, an offset, a turn, an
address mode and the nine-slice cut (docs/ui/117/clipping-and-masks.md "A picture's part"). Start at ``uv_map``
(the part as a matrix) and ``parts`` (the quads to draw); ``sample`` reads a picture at such coordinates. An engine
maps its files' values to these.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .matrices import IDENTITY, TINY, Matrix, apply, mul

BORDER, CLAMP, REPEAT = 0, 1, 2  # past the picture's edge: clear, its edge texels, again; the GPU shader's codes
EPSILON = 1e-4  # how far past an edge a coordinate may be and still count as inside it


@dataclass(frozen=True)
class SUv:
    """A picture's part under a box: ``matrix`` takes a place in the box (0..1 from its top left) to the picture's
    texture coordinate (0..1 across it), ``address`` says what lies past its edge."""

    matrix: Matrix = IDENTITY
    address: int = CLAMP

    def corners(self) -> tuple[tuple[float, float], ...]:
        """The texture coordinates of the box's corners, clockwise from the top left."""
        return tuple(apply(self.matrix, u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)))


WHOLE = SUv()


def uv_map(offset: tuple[float, float], scale: tuple[float, float], rotation_deg: float, is_rotated_after_scale: bool,
           picture_size: tuple[float, float], address: int = CLAMP) -> SUv:  # fmt: skip
    """The part of a picture: ``scale`` and ``rotation_deg`` act round the picture's centre in its own pixels
    (``picture_size``, the image asset's ``Size``; a picture that is not square keeps its aspect when turned), a positive
    rotation turning the shown picture counter-clockwise. With ``is_rotated_after_scale`` the scale acts on the place
    first. ``offset`` comes last, in the same pixels (clipping-and-masks.md "A picture's part")."""
    angle = math.radians(rotation_deg)
    cos, sin = math.cos(angle), math.sin(angle)
    if is_rotated_after_scale:  # rotation x scale: [[cos, -sin], [sin, cos]] x diag(sx, sy)
        a, b, c, d = cos * scale[0], sin * scale[0], -sin * scale[1], cos * scale[1]
    else:
        a, b, c, d = scale[0] * cos, scale[1] * sin, -scale[0] * sin, scale[1] * cos
    width, height = (float(picture_size[0]) or 1.0), (float(picture_size[1]) or 1.0)
    b, c = b * width / height, c * height / width  # from pixels to texture coordinates, 0..1 across each side
    a, b, c, d = (0.0 if abs(value) < TINY else value for value in (a, b, c, d))
    shift_x, shift_y = offset[0] / width, offset[1] / height
    matrix = (a, b, c, d, 0.5 + shift_x - 0.5 * (a + c), 0.5 + shift_y - 0.5 * (b + d))
    return SUv(matrix, address if address in (BORDER, CLAMP, REPEAT) else CLAMP)


def is_outside(matrix: Matrix) -> bool:
    """Whether a part reaches past the picture's edge."""
    coordinates = [value for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)) for value in apply(matrix, u, v)]
    return min(coordinates) < -EPSILON or max(coordinates) > 1.0 + EPSILON


def is_turned(matrix: Matrix) -> bool:
    """Whether a part is rotated or sheared (not a rectangle of the picture, mirrored or not)."""
    return abs(matrix[1]) > EPSILON or abs(matrix[2]) > EPSILON


def span(matrix: Matrix) -> tuple[float, float]:
    """The share of the picture a box's width and height run over (for the size a picture is decoded at)."""
    return math.hypot(matrix[0], matrix[1]), math.hypot(matrix[2], matrix[3])


def nine_slices(size: tuple[float, float], shown: tuple[float, float], nine: tuple[float, float, float, float]):
    """The parts of a nine-slice picture: (rectangle in the widget's units, the part of the box it takes, both
    ``x0, y0, x1, y1``). ``nine`` is the border as fractions of the picture (left, top, right, bottom); on screen the
    border keeps its natural size (``size``) but takes no more than half the ``shown`` box, and the middle stretches."""
    width, height = size
    shown_width, shown_height = shown
    scale_x, scale_y = shown_width / width if width else 1.0, shown_height / height if height else 1.0
    left, top, right, bottom = nine
    border_left, border_right = min(left * width, shown_width / 2), min(right * width, shown_width / 2)
    border_top, border_bottom = min(top * height, shown_height / 2), min(bottom * height, shown_height / 2)
    xs = (0.0, border_left / (scale_x or TINY), (shown_width - border_right) / (scale_x or TINY), width)
    ys = (0.0, border_top / (scale_y or TINY), (shown_height - border_bottom) / (scale_y or TINY), height)
    us, vs = (0.0, left, 1.0 - right, 1.0), (0.0, top, 1.0 - bottom, 1.0)
    out = []
    for i in range(3):
        for j in range(3):
            if xs[i + 1] > xs[i] and ys[j + 1] > ys[j] and us[i + 1] > us[i] and vs[j + 1] > vs[j]:
                out.append(((xs[i], ys[j], xs[i + 1], ys[j + 1]), (us[i], vs[j], us[i + 1], vs[j + 1])))
    return out


def parts(size: tuple[float, float], matrix: Matrix, nine, uv: SUv) -> list[tuple[tuple, Matrix]]:
    """The quads of a picture of ``size`` placed by ``matrix``: (rectangle in the widget's units, the matrix from a
    place in that rectangle, 0..1, to the picture's texture coordinate). One quad for a plain picture; a nine-slice's
    cut takes the same part of the picture as a plain one's (``uv``)."""
    if nine is None:
        return [((0.0, 0.0, size[0], size[1]), uv.matrix)]
    scale_x, scale_y = math.hypot(matrix[0], matrix[1]) or TINY, math.hypot(matrix[2], matrix[3]) or TINY
    out = []
    for rect, (u0, v0, u1, v1) in nine_slices(size, (size[0] * scale_x, size[1] * scale_y), nine):
        out.append((rect, mul(uv.matrix, (u1 - u0, 0.0, 0.0, v1 - v0, u0, v0))))
    return out


def sample(rgba, u, v, address: int):
    """A picture ``(h, w, 4)`` (straight alpha, uint8 or float32) read at the texture coordinates ``u``, ``v`` (arrays
    of one shape), bilinearly and in premultiplied colour (the game's UI shader always blends: no point sampling), with
    the address mode past its edge: clear outside it (``BORDER``), its edge texels (``CLAMP``) or the picture again
    (``REPEAT``). The result keeps ``rgba``'s type."""
    import numpy as np  # an optional extra

    height, width = rgba.shape[:2]
    texels = rgba.astype(np.float32)
    full = 1.0 if rgba.dtype == np.float32 else 255.0  # an opaque texel's alpha
    texels[..., :3] *= texels[..., 3:] / full
    x, y = u * width - 0.5, v * height - 0.5
    left, top = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    along, down = (x - left)[..., None], (y - top)[..., None]

    def fetch(column, row):
        if address == REPEAT:
            return texels[row % height, column % width]
        return texels[np.clip(row, 0, height - 1), np.clip(column, 0, width - 1)]

    upper = fetch(left, top) * (1 - along) + fetch(left + 1, top) * along
    lower = fetch(left, top + 1) * (1 - along) + fetch(left + 1, top + 1) * along
    out = upper * (1 - down) + lower * down
    if address == BORDER:
        out[(u < 0) | (u > 1) | (v < 0) | (v > 1)] = 0.0
    alpha = out[..., 3:]
    out[..., :3] = np.divide(out[..., :3] * full, alpha, out=np.zeros_like(out[..., :3]), where=alpha > 0)
    return out.astype(np.float32) if rgba.dtype == np.float32 else np.clip(np.rint(out), 0, 255).astype(np.uint8)


def region(rgba, matrix: Matrix, size_px: tuple[int, int], address: int):
    """The picture of ``size_px`` pixels (width, height) that a box shows of ``rgba`` through ``matrix`` (as ``sample``
    reads it), for a backend that draws only upright parts of a picture."""
    import numpy as np  # an optional extra

    width, height = size_px
    x = (np.arange(width, dtype=np.float64) + 0.5) / width
    y = (np.arange(height, dtype=np.float64) + 0.5) / height
    u = matrix[0] * x[None, :] + matrix[2] * y[:, None] + matrix[4]
    v = matrix[1] * x[None, :] + matrix[3] * y[:, None] + matrix[5]
    return sample(rgba, u, v, address)
