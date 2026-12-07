"""The easing curves of 2070's interface effects, by the game's own numbers, and the numbers of the names its Lua uses.

Start at ``ease(curve, t)``: the share of the way done at ``t`` (0 to 1) of an effect's time. The 19 curves are the
game's own [E]; which number each Lua name stands for is not read, so ``LUA_CURVES`` is [I]
(docs/ui/old-gui-engine.md §1.7).
"""

from __future__ import annotations

import math
from collections.abc import Callable

BACK = 1.70158  # the overshoot of the back curves
PERIOD = 0.3  # of the elastic curves
# [I] the Lua names, by their meaning
LUA_CURVES = {"Linear": 0, "EaseIn": 1, "EaseOut": 2, "EaseInOut": 3, "EaseInOutSine": 6, "EaseOutElastic": 11,
              "EaseInBack": 16, "EaseOutBack": 17}  # fmt: skip


def _elastic_in(t: float) -> float:
    if t <= 0.0 or t >= 1.0:
        return t
    return -(2.0 ** (10.0 * (t - 1.0))) * math.sin((t - 1.0 - PERIOD / 4) * 2.0 * math.pi / PERIOD)


def _elastic_out(t: float) -> float:
    return 1.0 - _elastic_in(1.0 - t)


def _bounce_out(t: float) -> float:
    if t < 1 / 2.75:
        return 7.5625 * t * t
    if t < 2 / 2.75:
        return 7.5625 * (t - 1.5 / 2.75) ** 2 + 0.75
    if t < 2.5 / 2.75:
        return 7.5625 * (t - 2.25 / 2.75) ** 2 + 0.9375
    return 7.5625 * (t - 2.625 / 2.75) ** 2 + 0.984375


def _bounce_in(t: float) -> float:
    return 1.0 - _bounce_out(1.0 - t)


def _back_in(t: float) -> float:
    return t * t * ((BACK + 1.0) * t - BACK)


def _back_out(t: float) -> float:
    return 1.0 - _back_in(1.0 - t)


def _joined(first: Callable[[float], float], second: Callable[[float], float]) -> Callable[[float], float]:
    """An in-out curve: ``first`` over the first half, ``second`` over the second, each at half its height."""
    return lambda t: first(2 * t) / 2 if t < 0.5 else 0.5 + second(2 * t - 1) / 2


def _exponential_in(t: float) -> float:
    return 0.0 if t <= 0.0 else 2.0 ** (10.0 * t - 10.0)


def _exponential_out(t: float) -> float:
    return 1.0 - _exponential_in(1.0 - t)


def _sine_in(t: float) -> float:
    return 1.0 - math.cos(t * math.pi / 2)


def _sine_out(t: float) -> float:
    return math.sin(t * math.pi / 2)


def _quadratic_out(t: float) -> float:
    return 1.0 - (1.0 - t) ** 2


# in the game's order; [I] the shape of each in-out curve (its two halves joined)
CURVES: tuple[Callable[[float], float], ...] = (
    lambda t: t,
    lambda t: t * t,
    math.sqrt,
    _joined(lambda t: t * t, _quadratic_out),
    _sine_in,
    _sine_out,
    _joined(_sine_in, _sine_out),
    _exponential_in,
    _exponential_out,
    _joined(_exponential_in, _exponential_out),
    _elastic_in,
    _elastic_out,
    _joined(_elastic_in, _elastic_out),
    _bounce_in,
    _bounce_out,
    _joined(_bounce_in, _bounce_out),
    _back_in,
    _back_out,
    _joined(_back_in, _back_out),
)


def ease(curve: int, t: float) -> float:
    """The share done at ``t`` of the time (cut to 0..1) by curve number ``curve``; an unknown number is linear [I]."""
    t = max(0.0, min(1.0, t))
    if t in (0.0, 1.0):
        return t
    return CURVES[curve](t) if 0 <= curve < len(CURVES) else t
