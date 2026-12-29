"""Plane geometry: the area of a polygon, its centre and whether a point lies in it (stdlib only, so
``buildings/``, ``systems/``, ``world/`` and ``islands/`` share one copy without importing each other)."""

from __future__ import annotations

from collections.abc import Sequence

Point = tuple[float, float]


def twice_area(points: Sequence[Point]) -> float:
    """The shoelace sum of a closed loop: twice its signed area, positive when it runs from +x towards +z. Whole
    corners give a whole number."""
    return sum(points[k - 1][0] * point[1] - point[0] * points[k - 1][1] for k, point in enumerate(points))


def signed_area(points: Sequence[Point]) -> float:
    """The area of a closed loop of corners, negative when it runs the other way."""
    return twice_area(points) / 2


def area(points: Sequence[Point]) -> float:
    """The area of a closed loop of corners, absolute."""
    return abs(signed_area(points))


def centroid(points: Sequence[Point]) -> Point:
    """The centre of mass of a polygon; the middle of its bounding box when it is flat (no area)."""
    twice, cx, cz = 0.0, 0.0, 0.0
    for k, (x1, z1) in enumerate(points):
        x0, z0 = points[k - 1]
        cross = x0 * z1 - x1 * z0
        twice += cross
        cx += (x0 + x1) * cross
        cz += (z0 + z1) * cross
    if abs(twice) > 1e-9:
        return cx / (3 * twice), cz / (3 * twice)
    return (
        (min(p[0] for p in points) + max(p[0] for p in points)) / 2,
        (min(p[1] for p in points) + max(p[1] for p in points)) / 2,
    )


def point_in_polygon(x: float, z: float, poly: Sequence[Point]) -> bool:
    """Whether ``(x, z)`` lies inside the polygon (even-odd rule; a point on an edge may fall either way)."""
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside
