"""The Romanization system of the reference sheet: the choice between the Roman and the native way and what buildings
carry for it (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "romanization",
        "romanization",
        "Romanization: the Roman against the native way of a region, what buildings and patrons add to it and the "
        "choice scene",
        features=(),
        ui_features=(SSelector("RomanizationChoiceScene"),),
        tags=(
            "Romanization",
            "RomanizationType",
            "RomanizationValue",
            "RomanizationUpgradeType",
            "RomanizationValuePerDevotion",
            "ConditionRomanization",
            "IsRomanizationActive",
        ),
        lua=(r"Romaniz",),
        kinds=(),
        facts=(
            "Romanization has no balancing asset of its own: the value is a block on the buildings that give it"
            " (Romanization: RomanizationType Roman or Regional, RomanizationValue), 101 assets (30 public services, 29"
            " mini institutions, 14 residences, the military towers, the temples, 2 aqueduct slots and 2 aqueduct"
            " distributors, a marsh irrigation source).",
            "A residence also names the type its upgrade gives (Residence7/RomanizationUpgradeType: 6 Regional, 3 Roman);"
            " a patron gives its type and a value per devotion (Patron/RomanizationType, RomanizationValuePerDevotion, 8"
            " patrons, 0.1 each).",
            "The choice is one scene asset (RomanizationChoiceScene): per region the first choice with its choice cards,"
            " their benefits and speciality benefits (links to icons of production chains, aqueduct connectors, canals and"
            " recruitment buildings).",
            "A region switches it on (Region/IsRomanizationActive, 2 regions); a quest trigger (7), a diplomacy reason"
            " (16), an item boost (2) and an achievement ask for it (ConditionRomanization, 26).",
            "The panels read eight Lua classes (the manager, the governor's domain data, the choice scene's data and"
            " object, the regional choice card, the property block).",
        ),
    ),
)
