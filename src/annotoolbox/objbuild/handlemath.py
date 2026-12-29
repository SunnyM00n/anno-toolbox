"""The maths of the handles over the 3D view without a window: the lines of a part's gizmo, which handle or vertex
is under the mouse, the ground point a click means.

``gizmo_polylines(pivot, mode, reach)`` gives the handles in model space, ``nearest_handle`` and ``nearest_vertex``
select among them on the screen (points are ``(x, y)`` pixels, ``None`` where a point is behind the eye),
``ground_point(ray, is_free)`` the snapped ground point under a ray. ``objbuild.handletool`` draws and drags.
docs/tool-suite.md section 23, "Handles in the view".
"""

from __future__ import annotations

import math

import numpy as np

from ..infra import plane
from ..render import picking
from . import areaedit, handles

MODES = ("off", "move", "rotate", "scale")
GRAB = 9.0  # pixels: a press this near a handle is the tool's
RING_POINTS = 48
REACH = 0.16  # the gizmo's size: this part of the distance from the eye to the pivot
SCALE_RING = 70.0  # pixels: the scale handle's circle about the pivot

SPoint = tuple[float, float]  # a screen position in pixels


def gizmo_reach(eye, pivot) -> float:
    """The length of the gizmo's axes: ``REACH`` of the distance from the eye to the pivot."""
    return REACH * float(np.linalg.norm(np.array([-eye[0], eye[1], eye[2]]) - pivot))


def gizmo_polylines(pivot, mode: str, reach: float) -> dict[str, list[np.ndarray]]:
    """The handles of a part's gizmo in model space by name: ``axis0..2`` and ``plane`` (move), ``ring0..2`` (rotate);
    the scale handle is a circle on the screen (``scale_ring``) and has none."""
    out: dict[str, list[np.ndarray]] = {}
    if mode == "move":
        out |= {f"axis{k}": [pivot, pivot + handles.AXES[k] * reach] for k in range(3)}
        inner, outer = 0.25 * reach, 0.55 * reach
        out["plane"] = [
            pivot + np.array([corner_x, 0, corner_z])
            for corner_x, corner_z in ((inner, inner), (outer, inner), (outer, outer), (inner, outer), (inner, inner))
        ]
    elif mode == "rotate":
        angles = np.linspace(0, 2 * math.pi, RING_POINTS + 1)
        for k in range(3):
            first_axis, second_axis = handles.AXES[(k + 1) % 3], handles.AXES[(k + 2) % 3]
            out[f"ring{k}"] = [
                pivot + reach * (math.cos(angle) * first_axis + math.sin(angle) * second_axis) for angle in angles
            ]
    return out


def scale_ring(centre: SPoint) -> list[SPoint]:
    """The scale handle's circle of ``SCALE_RING`` pixels about the pivot's place on the screen."""
    return [
        (centre[0] + math.cos(angle) * SCALE_RING, centre[1] + math.sin(angle) * SCALE_RING)
        for angle in np.linspace(0, 2 * math.pi, RING_POINTS + 1)
    ]


def polyline_distance(point: SPoint, points: list[SPoint | None]) -> float:
    """The distance in pixels from ``point`` to the nearest side of a polyline (infinite when no side is on screen)."""
    sides = [
        (start, end) for start, end in zip(points, points[1:], strict=False) if start is not None and end is not None
    ]
    return min((picking.on_segment(point, start, end)[2] for start, end in sides), default=math.inf)


def nearest_handle(position: SPoint, lines: dict[str, list[SPoint | None]]) -> str | None:
    """The name of the handle within ``GRAB`` pixels of ``position`` that is nearest (the move plane counts when the
    position is inside it; a point on its border may fall either way, a pixel of the grab area)."""
    best, found = GRAB, None
    for key, points in lines.items():
        shape = [point for point in points if point is not None]
        inside = key == "plane" and len(shape) == len(points) and plane.point_in_polygon(*position, shape)
        near = 0.0 if inside else polyline_distance(position, points)
        if near < best:
            best, found = near, key
    return found


def nearest_vertex(position: SPoint, points: list[SPoint | None]) -> int | None:
    """The index of the polygon's vertex within ``GRAB`` pixels of ``position``, the nearest one."""
    near = min(
        (
            (math.hypot(point[0] - position[0], point[1] - position[1]), k)
            for k, point in enumerate(points)
            if point is not None
        ),
        default=(math.inf, None),
    )
    return near[1] if near[0] <= GRAB else None


def ground_point(ray, is_free: bool) -> tuple[float, float] | None:
    """The point where a ray meets the ground, snapped to the grid unless ``is_free``; None when it misses."""
    hit = picking.ray_plane(ray, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    if hit is None:
        return None
    x, z = float(hit[0]), float(hit[2])
    return (x, z) if is_free else (areaedit.snap(x), areaedit.snap(z))
