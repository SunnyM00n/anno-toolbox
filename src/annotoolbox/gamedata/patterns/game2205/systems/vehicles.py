"""The vehicle systems of 2205's reference sheet: the simple vehicles, the animals and the walking inhabitants.

A simple vehicle carries goods or a rover's work, an animal lives on the ground, in the air or in the water, an inhabitant
walks (docs/system-patterns-2205.md, "What no system covers yet").
Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "vehicles",
        "units",
        "The vehicles that carry no attack, the animals and the walking inhabitants",
        features=(
            SSelector("SimpleVehicle"),
            SSelector("LandAnimal"),
            SSelector("Bird"),
            SSelector("Fish"),
            SSelector("FishShoal"),
            SSelector("Herd"),
            SSelector("AnimalGroup"),
            SSelector("Inhabitant"),
        ),
        kinds=("unit-simple-vehicle", "unit-animal", "unit-inhabitant"),
        facts=(
            "A simple vehicle (SimpleVehicle, 77) is a ship or rover that carries no attack: a model file, a walking type"
            " (67), a selection panel type (Vehicle, 54), a minimap token (21) and a sound emitter; the trade and the"
            " attack vehicles are other templates of other systems.",
            "An animal is one of four templates with the block Walking and a walking type (LandAnimal 17, Bird 9, Fish 7)"
            " or a group that places several of one model (Herd 14, AnimalGroup 12, FishShoal 6, with a water layer for"
            " three of them).",
            "An inhabitant (Inhabitant, 51) walks: a model file, a walking type (45), a night reaction that hides it in"
            " the night (7) and, for two, a walking sequence.",
            "The data holds the models and the walking types; where a walker goes and when a vehicle appears is the"
            " engine's.",
        ),
    ),
)
