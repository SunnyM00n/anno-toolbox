"""The faith system of the reference sheet: the belief attribute, the patrons, the temples and the devotion that grows
(the second worked example of docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "faith",
        "faith",
        "Faith: the belief attribute, the patrons and their devotion, the temples, the religion panel and the quests "
        "that set a religion",
        features=(
            SSelector("ReligionBalancing"),
            SSelector("Patron"),
            SSelector("PublicServiceRitualBuilding"),
            SSelector("ReligionObjectiveComponent"),
        ),
        ui_features=(SSelector("ReligionScene"), SSelector("ObjectMenuReligionScene")),
        tags=(
            "Belief",
            "Devotion",
            "ConditionDominantPatron",
            "PatronDevotion",
            "PreferredPatron",
            "PatronToPriest",
            "RomanizationValuePerDevotion",
            "SpeakerInfoPerDevotion",
        ),
        lua=(r"Religion", r"Patron", r"Deity"),
        kinds=(),
        facts=(
            "One balancing asset (ReligionBalancing) holds the whole system: the patrons list, the devotion rate by"
            " devotion reached, the thresholds of the dominant patron, of a wonder and of a ritual, and the time per belief"
            " step; the patrons are Patron assets (eleven).",
            "Belief is an attribute, a key in the attribute blocks of other assets: what a need gives"
            " (Need/NeedAttributes/Belief, 39 needs), what a buff adds (BuildingUpgrade/AdditionalAttributes/Belief and"
            " AreaNeedAttributeBuff/BonusAttributes/Belief) and what the city status reads (CityStatus/AttributeEffects"
            " Roman, Mixed and Regional); a festival list links the festivals of a belief (Festivals/*/Festival).",
            "A temple is a PublicServiceRitualBuilding (the Roman temple, the Celtic and the Greco-Roman wonders).",
            "The religion panel is two scene assets (ReligionScene, ObjectMenuReligionScene) over the Lua classes of the"
            " religion managers and the object menu's religion data.",
            "A quest sets a religion through a ReligionObjectiveComponent.",
        ),
    ),
)
