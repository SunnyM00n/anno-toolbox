"""The 3D tilt of an effect panel in 2070's interface as a plane projection, with no Qt.

Start at ``tilt_of(node)`` (the panel's ``XROT``, ``YROT``, ``ZROT``, centres and ``ZVALUE``) and ``homography`` (the
3 x 3 map of the screen plane that the tilt makes); ``project``, ``outline`` and ``compose`` use it, ``qt_order`` hands
it to a painter. The rule is docs/ui/old-gui-engine.md §1.3, "An effect panel tilts itself": about Y, then X, then Z,
pushed back so that ``ZVALUE`` 0 keeps its size, a perspective of one radian (vertical), the vanishing point at the
centre of ``VANISHINGPOINTWINDOW`` or of the panel [R]. What the files do not give is marked [I] below.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from ..sources.assetdb import decimal
from ..uicore.matrices import Rect
from .placing import SNode

FIELD_OF_VIEW = 1.0  # [R] vertical, in radians
VIEWPORT_HEIGHT = 1024.0  # [R] the reference height: the camera's distance and ZVALUE count in its half (512)
NEAR = 1e-6  # a corner whose depth factor is below this lies behind the camera
# row-major, acting on (x, y, 1): the projective map of the screen plane
Homography = tuple[float, float, float, float, float, float, float, float, float]
IDENTITY: Homography = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class STilt:
    """A panel's tilt: angles in radians [I: the sequences' ``YRot`` runs -1.57 to 1.57], the rotation centre as an offset
    from the panel's centre [I: the files have 0 and +-580 on one panel pair], the push back."""

    x_rot: float = 0.0
    y_rot: float = 0.0
    z_rot: float = 0.0
    pivot: tuple[float, float] = (0.0, 0.0)
    depth: float = 0.0
    vanishing_window: int = 0  # ``VANISHINGPOINTWINDOW``: a window's ``UNIQUEID``, 0 for the panel itself

    @property
    def is_flat(self) -> bool:
        return not (self.x_rot or self.y_rot or self.z_rot or self.depth)


def tilt_of(node: SNode) -> STilt | None:
    """The tilt an effect panel is set to; None for another kind of widget or a panel left flat."""
    if node.kind != "EFFECTPANEL":
        return None
    props = node.props
    tilt = STilt(
        decimal(props.get("XROT"), 0.0),
        decimal(props.get("YROT"), 0.0),
        decimal(props.get("ZROT"), 0.0),
        (decimal(props.get("XROTCENTER"), 0.0), decimal(props.get("YROTCENTER"), 0.0)),
        decimal(props.get("ZVALUE"), 0.0),
        int(decimal(props.get("VANISHINGPOINTWINDOW"), 0.0)),
    )
    return None if tilt.is_flat else tilt


def _turn(tilt: STilt) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """The first two columns of the rotation about Y, then X, then Z [E: the order; I: the signs] (a point of the plane
    has no depth, so the third column never counts); one row per axis."""
    cy, sy = math.cos(tilt.y_rot), math.sin(tilt.y_rot)
    cx, sx = math.cos(tilt.x_rot), math.sin(tilt.x_rot)
    cz, sz = math.cos(tilt.z_rot), math.sin(tilt.z_rot)
    # Ry: (x cy, y, -x sy); Rx on that: (x cy, y cx + x sy sx, y sx - x sy cx); Rz last
    ax, ay, az = (cy, 0.0), (sy * sx, cx), (-sy * cx, sx)
    return (
        (cz * ax[0] - sz * ay[0], cz * ax[1] - sz * ay[1]),
        (sz * ax[0] + cz * ay[0], sz * ax[1] + cz * ay[1]),
        az,
    )


def homography(
    tilt: STilt, rect: Rect, vanishing: tuple[float, float] | None = None, height: float = VIEWPORT_HEIGHT
) -> Homography:
    """The map a tilted panel's plane goes through, in the space ``rect`` is in. ``vanishing`` is the point the depth
    shrinks towards (the panel's centre without one); ``height`` the viewport's, which sets the camera's distance."""
    x, y, width, length = rect
    centre = (x + width / 2, y + length / 2)
    pivot = (centre[0] + tilt.pivot[0], centre[1] + tilt.pivot[1])
    point = vanishing if vanishing is not None else centre
    distance = (height / 2) / math.tan(FIELD_OF_VIEW / 2)
    push = tilt.depth * height / 2  # ZVALUE counts in half the reference height (the camera sits 1.83049 of them back)
    (xx, xy), (yx, yy), (zx, zy) = _turn(tilt)
    # w = R (p - pivot) + pivot - point, depth factor 1 + (z + ZVALUE) / distance, then back from the vanishing point:
    # the plane at depth 0 keeps its size
    rows = (
        (xx, xy, pivot[0] - point[0] - xx * pivot[0] - xy * pivot[1]),
        (yx, yy, pivot[1] - point[1] - yx * pivot[0] - yy * pivot[1]),
        (zx / distance, zy / distance, 1.0 + (push - zx * pivot[0] - zy * pivot[1]) / distance),
    )
    top, middle, below = rows
    return (
        top[0] + point[0] * below[0], top[1] + point[0] * below[1], top[2] + point[0] * below[2],
        middle[0] + point[1] * below[0], middle[1] + point[1] * below[1], middle[2] + point[1] * below[2],
        *below,
    )  # fmt: skip


def project(matrix: Homography, x: float, y: float) -> tuple[float, float] | None:
    """A point after the map; None where it lies behind the camera."""
    divisor = matrix[6] * x + matrix[7] * y + matrix[8]
    if divisor < NEAR:
        return None
    return (
        (matrix[0] * x + matrix[1] * y + matrix[2]) / divisor,
        (matrix[3] * x + matrix[4] * y + matrix[5]) / divisor,
    )


def outline(matrix: Homography, rect: Rect) -> Rect | None:
    """The bounds of ``rect`` after the map; None when a corner lies behind the camera."""
    x, y, width, length = rect
    corners = [project(matrix, px, py) for px, py in ((x, y), (x + width, y), (x, y + length), (x + width, y + length))]
    if any(corner is None for corner in corners):
        return None
    xs, ys = [c[0] for c in corners if c], [c[1] for c in corners if c]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def compose(outer: Homography, inner: Homography) -> Homography:
    """``outer`` after ``inner`` (a point goes through ``inner`` first)."""
    return tuple(  # type: ignore[return-value]
        sum(outer[row * 3 + k] * inner[k * 3 + column] for k in range(3)) for row in range(3) for column in range(3)
    )


def from_affine(matrix: tuple[float, float, float, float, float, float]) -> Homography:
    """An affine ``uicore.matrices.Matrix`` as a map of the same kind."""
    xx, yx, xy, yy, offset_x, offset_y = matrix
    return (xx, xy, offset_x, yx, yy, offset_y, 0.0, 0.0, 1.0)


def qt_order(matrix: Homography) -> Homography:
    """The nine values of a ``QTransform`` (it takes row vectors: the transpose)."""
    return (matrix[0], matrix[3], matrix[6], matrix[1], matrix[4], matrix[7], matrix[2], matrix[5], matrix[8])


def vanishing_of(tilt: STilt, find: Callable[[int], Rect | None]) -> tuple[float, float] | None:
    """The centre of the window ``VANISHINGPOINTWINDOW`` names, or None for the panel's own [I: by ``UNIQUEID``].
    ``find`` gives a window's rectangle on the screen, the space ``homography`` works in."""
    if not tilt.vanishing_window:
        return None
    window = find(tilt.vanishing_window)
    if window is None:
        return None
    x, y, width, length = window
    return x + width / 2, y + length / 2
