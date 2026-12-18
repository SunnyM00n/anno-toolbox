"""The easing curves of 2070's interface effects, by the game's own numbers, and the numbers of the names its Lua uses.

Start at ``ease(curve, t)``: the share of the way done at ``t`` (0 to 1) of an effect's time. The 19 curves are the
game's own [E]; the shapes are the shared library's (``uimodel/curves``), ``CURVE_NAMES`` says which one each number is.
The numbers of six Lua names are read from the program, those of ``EaseInOutSine`` and ``EaseInBack`` stay [I] in
``LUA_CURVES`` (docs/ui/old-gui-engine.md §1.7).
"""

from __future__ import annotations

from ..uimodel import curves

# [E] the numbers of Linear, EaseIn, EaseOut, EaseInOut, EaseOutElastic and EaseOutBack, read from the program;
# [I] EaseInOutSine and EaseInBack, by their meaning
LUA_CURVES = {"Linear": 0, "EaseIn": 1, "EaseOut": 2, "EaseInOut": 3, "EaseInOutSine": 6, "EaseOutElastic": 11,
              "EaseInBack": 16, "EaseOutBack": 17}  # fmt: skip

# in the game's order; [I] the shape of each in-out curve (its two halves joined)
CURVE_NAMES: tuple[str, ...] = (
    "Linear",
    "Quad_In",
    curves.ROOT_OUT,
    "Quad_InOut",
    "Sine_In",
    "Sine_Out",
    "Sine_InOut",
    "Expo_In",
    "Expo_Out",
    "Expo_InOut",
    "Elastic_In",
    "Elastic_Out",
    "Elastic_InOut",
    "Bounce_In",
    "Bounce_Out",
    "Bounce_InOut",
    "Back_In",
    "Back_Out",
    "Back_InOut",
)


def ease(curve: int, t: float) -> float:
    """The share done at ``t`` of the time (cut to 0..1) by curve number ``curve``; an unknown number is linear [I]."""
    t = max(0.0, min(1.0, t))
    if t in (0.0, 1.0):
        return t
    return curves.ease(CURVE_NAMES[curve], t) if 0 <= curve < len(CURVE_NAMES) else t
