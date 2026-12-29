"""The monuments and the build permits of the reference sheet: the monument buildings, the monument events they start and
the permits that let the player build more (docs/reference/asset-patterns.md, "Anno 117").
Nothing here was run in the game."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "monuments",
        "monuments",
        "Monuments: the unique buildings of a region",
        features=(SSelector("Monument"),),
        kinds=("building-monument",),
        facts=(
            "A monument is a Monument asset (11 in the install): a unique building with a factory block, a culture block,"
            " a quest object block and the usual building blocks, so a monument is a building like the others that the"
            " player may place once.",
        ),
    ),
    SSystem(
        "monument-events",
        "monuments",
        "Monument events: the events a monument starts and the festivals they begin",
        features=(SSelector("MonumentEvent"),),
        tags=(
            "MonumentEvent",
            "MonumentEventBuilding",
            "MonumentEventStarts",
            "MonumentEventStartedFestival",
            "MonumentEventGUID",
            "MonumentEventsActive",
            "MonumentEventsFinished",
            "ConditionMonumentEventsActive",
        ),
        facts=(
            "A monument event is a MonumentEvent asset (6 in the install). The building that holds one carries a"
            " MonumentEventBuilding block (2 assets), a start sits on one asset (MonumentEventStarts), a festival may be"
            " begun by one (MonumentEventStartedFestival) and 20 assets, the trigger conditions among them, ask whether"
            " events are active (MonumentEventsActive, ConditionMonumentEventsActive).",
        ),
    ),
    SSystem(
        "build-permits",
        "permits",
        "Build permits: the extra buildings a buff lets the player place",
        features=(SSelector("MetaBuff"),),
        tags=("Permit", "AdditionalBuildPermits", "BuffAdditionalPermit"),
        facts=(
            "A permit is an entry of the AdditionalBuildPermits list of a meta buff (one asset) that raises how many of a"
            " building the player may place; the item text that names it is BuffAdditionalPermit. The sheet finds no asset"
            " template of a permit building.",
        ),
    ),
)
