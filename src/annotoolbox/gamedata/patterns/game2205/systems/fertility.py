"""The fertility system of 2205's reference sheet: what a slot factory needs to work.

A fertility asset names a condition of the ground a factory on a slot needs (docs/system-patterns-2205.md, "What no system
covers yet"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "fertility",
        "economy",
        "What the ground must give a factory on a slot",
        features=(SSelector("Fertility"),),
        kinds=("economy-fertility",),
        facts=(
            "A fertility (Fertility, 20) is an asset of three blocks: Standard (an icon), Text and Fertility; the 20 are"
            " named for a product or a deposit (rice, algae, fruit, flax, grapes, soy, cobalt, diamond) and all carry an"
            " English text still marked Edit.",
            "Which factory needs which fertility, and how it shows on the ground, is in the factories and the slots of"
            " other systems; the fertility asset itself holds no number.",
        ),
    ),
)
