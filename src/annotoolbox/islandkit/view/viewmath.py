"""The island view's maths that need no window: the brush's ring on the ground and the pick of an object by the sphere
round its crown. ``desktop.desktopview.CIslandView`` draws and asks; these take plain values."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable

import numpy as np

RING_SEGMENTS = 64  # the brush ring's lines
RING_LIFT = 0.2  # the ring floats this far over the ground (tiles)


def brush_ring(session, centre, radius_tiles: float, rgba: tuple) -> np.ndarray:
    """The line segments of the brush's ring round ``centre`` on the ground: x, height, z and the colour per point."""
    angles = np.linspace(0, 2 * math.pi, RING_SEGMENTS + 1)
    ring = []
    for start_rad, end_rad in zip(angles[:-1], angles[1:], strict=True):
        for angle_rad in (start_rad, end_rad):
            x, z = centre[0] + radius_tiles * math.cos(angle_rad), centre[2] + radius_tiles * math.sin(angle_rad)
            ring.append((x, session.height_at(session.m_size_tiles - x, z) + RING_LIFT, z, *rgba))
    return np.asarray(ring, "f4")


def crown_pick(
    entries: Iterable,
    origin: np.ndarray,
    direction: np.ndarray,
    nearest,
    best: float,
    *,
    to_view: Callable,
    radius_of: Callable,
    layers: dict,
    is_gpu_pick: bool,
):
    """The entry a ray hits through the sphere round its crown, nearer than ``best`` along the ray; ``nearest`` (the
    entry the id picture found, or None) stays when none is nearer. Banner leaves are points the shader spreads, so a
    tree is also hit through its crown; with a picture to read, only trees go by sphere."""
    found = nearest
    for entry in entries:
        tree = entry.base.get("template") == "Tree"
        if (is_gpu_pick and not tree) or not entry.shown or not layers.get(entry.layer, True):
            continue
        radius_tiles = radius_of(entry) * 0.5
        crown = to_view(entry.position) + np.array([0, radius_tiles, 0])
        along = float(np.dot(crown - origin, direction))
        if along > 0 and np.linalg.norm(origin + along * direction - crown) < radius_tiles and along < best:
            best, found = along, entry
    return found
