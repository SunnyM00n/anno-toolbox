"""The population and needs system of the reference sheet: the population levels and groups, the residences, the needs
and their attributes, and the blocks that read or change them (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "population-needs",
        "population",
        "Population and needs: the levels and groups of inhabitants, the residences, the needs a level asks for and "
        "the attributes they give, the buffs and conditions that touch them",
        features=(
            SSelector("PopulationLevel"),
            SSelector("PopulationGroup7"),
            SSelector("ResidenceBuilding"),
            SSelector("Need"),
            SSelector("NeedCategoryConfig"),
            SSelector("NeedAttributeFeature"),
        ),
        ui_features=(
            SSelector("UIConfigPopulation"),
            SSelector("ObjectmenuResidenceScene"),
            SSelector("NeedsUnlockNotificationScene"),
        ),
        tags=(
            "Residence7",
            "NeedsList",
            "NeedConsumptionRate",
            "UpgradeThreshold",
            "Need",
            "NeedAttributes",
            "NeedProduct",
            "NeedCategoryType",
            "NeedCategorys",
            "SupplyWeight",
            "PopulationLevel",
            "PopulationLevels",
            "PopulationParticipant",
            "PopulationTier",
            "PopulationToWorkforceFactor",
            "ConnectedWorkforce",
            "Population",
            "Happiness",
            "Prestige",
            "Knowledge",
            "FireSafety",
            "AdditionalNeedAttributes",
            "AdditionalNeedsDemand",
            "ChangeNeedAttributesOf",
            "NeedProvidedNeedAttributes",
            "ProvidedNeed",
            "ProvidedNeedUpgrade",
            "ProvidedNeedProduct",
            "AreaNeedAttributeBuff",
            "ConditionNeedAttributeCounter",
            "ConditionNeedCategoryFulfillment",
            "ConditionNeedFulfillment",
            "ConditionNeedTrend",
            "ConditionQuestNeedCategoryFulfillment",
            "EntryNeedsToBeUnlocked",
            "RegionalResidenceUpgradeUnlock",
            "RomanResidenceUpgradeUnlock",
            "PopulationConsumption",
        ),
        lua=(r"Population", r"Residence", r"Need"),
        kinds=("goods-population-level", "goods-population-group", "goods-need", "building-residence"),
        facts=(
            "A population level (PopulationLevel, 14) is one tier of inhabitants of a region: its participant, its tier,"
            " the workforce it connects (ConnectedWorkforce) and the share of its people that count as workers"
            " (PopulationToWorkforceFactor); a population group (PopulationGroup7, 3: Roman, Celtic, Egyptian) lists the"
            " levels of one region.",
            "A residence (ResidenceBuilding, 14) is one level's house: its Residence7 block names the level it houses,"
            " the needs it asks for (NeedsList: a list of items that each link a Need asset and give its consumption"
            " rate, NeedConsumptionRate, 221 items) and the thresholds per need category that upgrade it"
            " (UpgradeThreshold: Public, Food, Fashion).",
            "A need (Need, 151) names the good it asks for (NeedProduct), its category (NeedCategoryType on 124 needs:"
            " Fashion, Food, Household, Wonders, Culture; NeedCategoryConfig lists six categories, Public among them),"
            " its supply weight and the"
            " attributes it gives (NeedAttributes: Population, Money, Prestige, Happiness, Belief, Health, Knowledge,"
            " FireSafety); a need is an asset of its own, so a mod adds one without touching a residence's template.",
            "The attributes are keys of a block that other assets carry too: a buff adds them to a residence"
            " (AdditionalNeedAttributes, ChangeNeedAttributesOf), an area buff adds them for a whole area"
            " (AreaNeedAttributeBuff), and a buff can provide a need (ProvidedNeed) or raise the demand"
            " (AdditionalNeedsDemand). NeedAttributeFeature is the one asset that names the attributes' icons, texts"
            " and the prestige limit.",
            "Quests, diplomacy reasons, items and triggers read the system through conditions"
            " (ConditionNeedAttributeCounter, ConditionNeedCategoryFulfillment, ConditionNeedFulfillment,"
            " ConditionNeedTrend, ConditionQuestNeedCategoryFulfillment); a sequence waits for a need to be unlocked"
            " (EntryNeedsToBeUnlocked); a region unlocks its residence upgrades (RomanResidenceUpgradeUnlock,"
            " RegionalResidenceUpgradeUnlock).",
            "The panels are three scene assets (UIConfigPopulation, ObjectmenuResidenceScene,"
            " NeedsUnlockNotificationScene) over the Lua classes of the area's population, need-attribute and need-unlock"
            " managers and the object menu's residence data.",
            "The city status asks for a population (PopulationTier under EconomyFeature's CityStatusFeature, Level2 to"
            " Level4); the saturation tracking of the consumption (PopulationConsumption) is in EconomyFeature.",
            "The workforce side (ConnectedWorkforce, PopulationToWorkforceFactor, the workforce buffs) and the city"
            " status belong to the workforce system; here they are only the population's link to it.",
        ),
    ),
)
