"""The shared Lua effects of 2070's dialogs as data: what ``MainMenuUtils`` and the panel slides do to a widget, with
no Lua run.

Start at ``SHARED`` (function name to effect) and ``timeline`` (an effect as timed steps). The values are those of
``data/scripts/fastgui.lua`` [F]; the effect kinds (a change over time, a set, a delay, series and parallel) are the
program's (docs/ui/old-gui-engine.md §1.7).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .curves2070 import LUA_CURVES

# the properties an effect changes: scale_x, scale_y, alpha, left, top (in the parent's client area), width, height,
# rotation (degrees, in the plane), y_rotation (radians, a 3D tilt), tint (``HSV;h;s;v``) and visible
Values = Mapping[str, float | str | bool]


@dataclass(frozen=True)
class SChange:
    """Values moving from what the widget has to ``to`` over ``seconds`` on the curve ``curve`` (a Lua name)."""

    to: Values
    curve: str = "Linear"
    seconds: float = 0.0
    is_loop: bool = False  # [I] each repetition goes on from where the last one ended


@dataclass(frozen=True)
class SSet:
    """Values set at once."""

    to: Values


@dataclass(frozen=True)
class SDelay:
    seconds: float


@dataclass(frozen=True)
class SSeries:
    parts: tuple[object, ...]


@dataclass(frozen=True)
class SParallel:
    parts: tuple[object, ...]


Effect = SChange | SSet | SDelay | SSeries | SParallel


@dataclass(frozen=True)
class SStep:
    """One part of an effect on the clock: ``values`` reached between ``start`` and ``end`` seconds."""

    start: float
    end: float
    values: Values
    curve: int = 0
    is_loop: bool = False


def timeline(effect: Effect, at: float = 0.0) -> tuple[list[SStep], float]:
    """The steps of an effect from ``at`` seconds on, and when it is done."""
    if isinstance(effect, SSet):
        return [SStep(at, at, effect.to)], at
    if isinstance(effect, SDelay):
        return [], at + effect.seconds
    if isinstance(effect, SChange):
        end = at + effect.seconds
        return [SStep(at, end, effect.to, LUA_CURVES.get(effect.curve, 0), effect.is_loop)], end
    steps: list[SStep] = []
    done = at
    for part in effect.parts:
        found, ends = timeline(part, done if isinstance(effect, SSeries) else at)  # type: ignore[arg-type]
        steps += found
        done = max(done, ends)
    return steps, done


def _scale(factor: float, seconds: float) -> SChange:
    return SChange({"scale_x": factor, "scale_y": factor}, "EaseInOutSine", seconds)


def _slide(left: float) -> SChange:
    return SChange({"left": left}, "EaseIn", 0.1)


def _highlight_star() -> SSeries:
    return SSeries((
        SSet({"width": 14.0, "height": 14.0, "alpha": 1.0, "tint": "HSV;0;0;0"}),
        SDelay(2.0),
        SSet({"tint": "HSV;0;100;100", "alpha": 0.0, "width": 50.0, "height": 50.0}),
        SParallel((SChange({"width": 14.0, "height": 14.0}, "EaseIn", 0.3), SChange({"alpha": 1.0}, "EaseIn", 0.1))),
    ))  # fmt: skip


@dataclass(frozen=True)
class SShared:
    """A shared function: its effect, whether it runs only on an enabled widget, and whether it first stops what runs."""

    effect: Effect
    needs_enabled: bool = False
    does_stop: bool = False


SHARED: dict[str, SShared] = {
    "MainMenuUtils.ButtonScaleUp": SShared(_scale(1.0, 0.075), needs_enabled=True),
    "MainMenuUtils.ButtonScaleDown": SShared(_scale(0.8, 0.075)),
    "MainMenuUtils.ButtonBounceDown": SShared(_scale(0.9, 0.05), needs_enabled=True),
    "MainMenuUtils.ButtonBounceUp": SShared(_scale(1.0, 0.05)),
    "MainMenuUtils.ButtonSetToggledSize": SShared(SSet({"scale_x": 1.0, "scale_y": 1.0})),
    "MainMenuUtils.CheckBoxMouseEnter": SShared(_slide(0.0), needs_enabled=True),
    "MainMenuUtils.CheckBoxMouseExit": SShared(_slide(-5.0)),
    "MainMenuUtils.CheckBoxRightMouseEnter": SShared(_slide(0.0), needs_enabled=True),
    "MainMenuUtils.CheckBoxRightMouseExit": SShared(_slide(5.0)),
    "MainMenuUtils.HighlightStar": SShared(_highlight_star(), does_stop=True),
    "MainMenuUtils.HighlightButton": SShared(SSet({"tint": "HSV;200;20;100", "scale_x": 1.0, "scale_y": 1.0})),
    "MainMenuUtils.UnhighlightButton": SShared(SSet({"tint": "HSV;0;100;100", "scale_x": 0.8, "scale_y": 0.8})),
    "MainMenuUtils.PresentPopup": SShared(
        SSeries(
            (
                SChange({"y_rotation": -1.67}, "EaseInOutSine", 0.001),
                SChange({"y_rotation": 0.0}, "EaseOutBack", 0.7),
            )
        )
    ),  # fmt: skip
    "MainMenuUtils.HidePopup": SShared(
        SSeries(
            (
                SChange({"y_rotation": 1.67}, "EaseOutBack", 0.9),
                SSet({"visible": False}),
            )
        )
    ),  # fmt: skip
    "LobbyCharacter.SlideInPanel": SShared(
        SSeries(
            (
                SSet({"left": -300.0, "top": 0.0}),
                SChange({"left": 0.0, "top": 0.0}, "EaseOutBack", 0.5),
            )
        ),
        does_stop=True,
    ),  # fmt: skip
    "LobbyCharacter.SlideOutPanel": SShared(
        SSeries(
            (
                SSet({"left": 0.0, "top": 0.0}),
                SChange({"left": -300.0, "top": 0.0}, "EaseInBack", 0.4),
            )
        )
    ),  # fmt: skip
}


def rotating(radians: float, seconds: float) -> SChange:
    """The endless turn of a ring in its plane: ``radians`` per ``seconds``."""
    return SChange({"rotation": math.degrees(radians)}, "Linear", seconds, is_loop=True)


def fading(alpha: float, curve: str, seconds: float) -> SChange:
    return SChange({"alpha": alpha}, curve, seconds)


# what a script may name beside the shared functions: the single effects it constructs itself
INLINE: Mapping[str, Callable[..., Effect]] = {"FxAlpha": fading}
