"""2070's fixed point: lengths, positions, speeds, factors and percentages are stored as whole numbers times 4096, and a
direction as degrees times 4096. One name for the unit, and the few conversions every reader repeats."""

from __future__ import annotations

import math

FIXED = 4096  # stored units to one tile, one unit of a factor or one degree


def tiles(stored: float) -> float:
    """A stored length, position or factor as the number it means."""
    return stored / FIXED


def stored(value: float) -> int:
    """A length, position or factor as the whole number 2070 stores."""
    return round(value * FIXED)


def degrees(stored_direction: float) -> float:
    """A stored direction in degrees."""
    return stored_direction / FIXED


def yaw_rad(stored_direction: float) -> float:
    """A stored direction in radians, as it comes (no wrapping, no rounding: the callers that need either do it)."""
    return math.radians(stored_direction / FIXED)
