"""The unit kinds of the asset reference sheet: ships, submarines, aircraft, weapon elements, buffs and attack types.

Each kind picks 117's assets by template and name. Ships, submarines, aircraft and sea objects are all ``NavalUnit``
assets. The reference sheet is docs/reference/asset-patterns.md.
"""

from __future__ import annotations

from ..patternkind117 import SKind, SSelector

AREA = "units"

KINDS = (
    SKind(
        "unit-naval-ship",
        AREA,
        "a ship, submarine or aircraft: 117's modular warships and flagships on the NavalUnit template",
        (SSelector("NavalUnit", "ModularShip|Flagship|Aífe"),),
    ),
    SKind(
        "unit-naval-object",
        AREA,
        "a unit that is no ship: a sea mine, a tornado or a pet, written on NavalUnit; compared with all 117's NavalUnits",
        (SSelector("NavalUnit"),),
    ),
    SKind(
        "unit-ship-configuration",
        AREA,
        "the module set of a ship (hull, mast, weapon slots)",
        (SSelector("ShipConfiguration"),),
    ),
    SKind(
        "unit-ship-element",
        AREA,
        "a weapon element of a ship: a ShipModuleElement with its attack behaviors",
        (SSelector("LinkedElement", "ShipModuleElement"),),
    ),
    SKind(
        "unit-ship-buff",
        AREA,
        "a buff on ships: cargo speed steps, the special actions' states (stealth, hold, white flag) and the buff an item gives a ship",
        (SSelector("ShipBuff"),),
    ),
    SKind("unit-land", AREA, "a land unit", (SSelector("LandUnit", "^Troop "),)),
    SKind(
        "unit-attack-type",
        AREA,
        "an attack type",
        (SSelector("AttackType"),),
    ),
    SKind(
        "unit-attack-modifier",
        AREA,
        "an attack modifier",
        (SSelector("AttackModifier"),),
    ),
)
