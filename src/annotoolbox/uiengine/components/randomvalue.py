"""The ``RandomValueGenerator`` component: ``Generate`` is its only trigger and sets ``RandomValue`` to ``MinValue`` +
r x (``MaxValue`` - ``MinValue``), r drawn in steps of 1e-7 from [0, 1) by one game-wide generator seeded from the clock
(``MinValue`` > ``MaxValue`` is not checked). Nothing draws when the component is added, so at rest the declared 0
stays and the preview invents no value: only Play mode draws, from a seeded generator of its own (``draw``), and says
so. ``OnGenerated`` fires after every ``Generate``. Start at ``draw``. Round 8 answer; docs/ui/117/coverage.md row 46.
"""

from __future__ import annotations

import random

from .core import SComponentKind
from .interaction import value

RANDOM_VALUE_GUID = "99245dee"
MIN_VALUE, MAX_VALUE, RANDOM_VALUE = 0x73540C4B, 0x7F6AF2F2, 0x799B511D
GENERATE, ON_GENERATED = 0x7B14D4E8, 0x76556C3C
STEPS = 10_000_000  # r is a whole number of these steps below 1
SEED = 1  # Play mode's generator starts here, so a session draws the same values again


def draw(hit, uid: int, generator: random.Random) -> float | None:
    """The value a ``Generate`` of the component ``uid`` of a placed widget gives; None where a bound is not a number."""
    low, high = (value(hit, uid, bound, 0.0) for bound in (MIN_VALUE, MAX_VALUE))  # the declared defaults are 0
    if not all(isinstance(bound, (int, float)) and not isinstance(bound, bool) for bound in (low, high)):
        return None
    return float(low) + generator.randrange(STEPS) / STEPS * (float(high) - float(low))


KIND = SComponentKind(
    RANDOM_VALUE_GUID,
    pending="nothing draws until Generate: the declared 0 stays at rest, and only a draw in Play mode (seeded) is shown",
)
