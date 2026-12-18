"""One easing library for every UI source: the names of the curves and the share of the way done at a time.

``ease(name, fraction)`` is the share done (0 to 1) of a time by a neutral curve name (``Quad_InOut``); an unknown name
is linear. The Phoenix games' ease types are these names, and 2070's curve numbers are a table over them
(``guiold/curves2070``). ``ease_bezier`` shapes a curve by two handles, as a keyframe's tangents do.
docs/ui/source-layers.md, "The package uimodel".
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

FAMILIES = ("Sine", "Quad", "Cubic", "Quart", "Quint", "Expo", "Circ", "Back", "Elastic", "Bounce")
WAYS = ("In", "Out", "InOut")
LINEAR = "Linear"
ROOT_OUT = "Root_Out"  # the square root: 2070's curve 2 has no Widget Library name
HOLD = "Hold"  # the value stays until the next key: a movie's frames, a Phoenix key of interpolator 0
NAMES = (LINEAR, *(f"{family}_{way}" for family in FAMILIES for way in WAYS), ROOT_OUT, HOLD)
BEZIER_STEPS = 48  # halvings of the search for the share a handle curve reaches at a time: 2**-48 of the range


def _bounce_out(fraction: float) -> float:
    amplitude, divisor = 7.5625, 2.75
    if fraction < 1 / divisor:
        return amplitude * fraction * fraction
    if fraction < 2 / divisor:
        fraction -= 1.5 / divisor
        return amplitude * fraction * fraction + 0.75
    if fraction < 2.5 / divisor:
        fraction -= 2.25 / divisor
        return amplitude * fraction * fraction + 0.9375
    fraction -= 2.625 / divisor
    return amplitude * fraction * fraction + 0.984375


# each family's "In" curve; "Out" and "InOut" are made of it
_IN: dict[str, Callable[[float], float]] = {
    LINEAR: lambda f: f,
    "Sine": lambda f: 1 - math.cos(f * math.pi / 2),
    "Quad": lambda f: f**2,
    "Cubic": lambda f: f**3,
    "Quart": lambda f: f**4,
    "Quint": lambda f: f**5,
    "Expo": lambda f: 0.0 if f <= 0 else 2 ** (10 * f - 10),
    "Circ": lambda f: 1 - math.sqrt(max(0.0, 1 - f * f)),
    "Back": lambda f: 2.70158 * f**3 - 1.70158 * f**2,
    "Elastic": lambda f: f if f in (0.0, 1.0) else -(2 ** (10 * f - 10)) * math.sin((f * 10 - 10.75) * 2 * math.pi / 3),
    "Bounce": lambda f: 1 - _bounce_out(1 - f),
}


def ease(name: str, fraction: float) -> float:
    """The share done at ``fraction`` (cut to 0..1) of the time by a curve name; an unknown name is linear."""
    fraction = min(1.0, max(0.0, fraction))
    if name == HOLD:
        return 1.0 if fraction >= 1.0 else 0.0
    if name == ROOT_OUT:
        return math.sqrt(fraction)
    family, _, way = name.partition("_")
    curve = _IN.get(family, _IN[LINEAR])
    if way == "Out":
        return 1 - curve(1 - fraction)
    if way == "InOut":
        return curve(2 * fraction) / 2 if fraction < 0.5 else 1 - curve(2 - 2 * fraction) / 2
    return curve(fraction)


@dataclass(frozen=True)
class SBezier:
    """A cubic curve from (0, 0) to (1, 1) shaped by two handles (x as the share of the time, y of the way): the
    start key's out handle and the end key's in handle."""

    out_handle: tuple[float, float] = (1 / 3, 1 / 3)
    in_handle: tuple[float, float] = (2 / 3, 2 / 3)


def _bezier(first: float, second: float, along: float) -> float:
    """One axis of a cubic Bezier from 0 to 1 with the handles ``first`` and ``second`` at ``along`` (0..1)."""
    rest = 1 - along
    return 3 * rest * rest * along * first + 3 * rest * along * along * second + along**3


def ease_bezier(curve: SBezier, fraction: float) -> float:
    """The share done at ``fraction`` of the time on a handle curve; the handles' x stay in 0..1, so time only grows."""
    fraction = min(1.0, max(0.0, fraction))
    if fraction in (0.0, 1.0):  # the curve starts at (0, 0) and ends at (1, 1)
        return fraction
    low, high = 0.0, 1.0
    for _ in range(BEZIER_STEPS):
        middle = (low + high) / 2
        if _bezier(min(1.0, max(0.0, curve.out_handle[0])), min(1.0, max(0.0, curve.in_handle[0])), middle) < fraction:
            low = middle
        else:
            high = middle
    return _bezier(curve.out_handle[1], curve.in_handle[1], (low + high) / 2)
