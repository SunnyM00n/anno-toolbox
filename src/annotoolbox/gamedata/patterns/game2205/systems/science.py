"""The science system in 2205's reference sheet: the researches, their effects and the pools the effects work on.
Nothing here was run in the game (docs/reference/asset-patterns.md, "Anno 2205")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "science",
        "science",
        "Science: the researches by industry and tier, their corporation, building and vehicle effects and the pools "
        "an effect works on",
        features=(
            SSelector("ScienceResearch"),
            SSelector("ScienceEffect"),
            SSelector("ScienceBuildingEffect"),
            SSelector("ScienceVehicleEffect"),
            SSelector("UpgradePool"),
        ),
        ui_features=(SSelector("ObjectmenuLaboratoryFrame"), SSelector("InfoTip", "Science|Research|Technology")),
        tags=(
            "ActiveResearchKnowledgeCosts",
            "ActiveResearchScienceEffects",
            "ResearchIndustryType",
            "ResearchTierLevel",
            "ResearchDuration",
            "ResearchDescription",
            "ScienceEffectType",
            "ScienceRewardIncrease",
            "ScienceInfluenceIncrease",
            "BuildingEffect",
            "AffectedIndustry",
            "AffectedObjects",
            "CorporationEffect",
            "ObjectOrPool",
            "ModuleLimitUpgrade",
            "PopulationUpgrade",
            "VehicleUpgrade",
            "SpecialActionUpgrade",
            "=GiveResources",
            "=GiveResourcesPeriodically",
            "=UnlockAsset",
            "=ReduceConstructionCost",
            "=IncreaseIncomeForTradedGoods",
            "=ReduceTradeExpenseForGoods",
            "RequiredResearches_OR",
            "PermanentScienceEffects",
            "ScienceGiftedResources",
            "AffectedCorporation",
            "=EnableSpecialAction",
            "=UpgradeSpecialActions",
            "=ResidentsGenerateEnergy",
            "=AndroidsGenerateWorkforce",
            "=IncreaseQuestResourceReward",
            "=ConstructionMaterialGlobalShared",
        ),
        movies=(r"ScienceTree",),
        kinds=("science-research", "science-effect", "science-building-effect", "science-upgrade-pool"),
        facts=(
            "A research (ScienceResearch, 80) belongs to one of five industries (ResearchIndustryType) and a tier"
            " (ResearchTierLevel), costs knowledge (ActiveResearchKnowledgeCosts) and lists the effects it switches on"
            " (ActiveResearchScienceEffects: building, corporation and vehicle effects) and the effects that stay"
            " (PermanentScienceEffects). It names the researches it needs (RequiredResearches_OR: any one of them;"
            " 75 researches have the list).",
            "An effect is one of three templates: ScienceEffect (corporation-wide; 71), ScienceBuildingEffect (on"
            " buildings of an industry or of a pool; 28) and ScienceVehicleEffect (2). ScienceEffectType has 23 values; the"
            " corporation-wide effects use: give resources (20) once or periodically (4), unlock an asset (10: always a trade"
            " route vehicle), raise a quest reward, raise the income for traded goods or cut the trade expense (5 each),"
            " espionage alerts and bonus, a larger orbit build radius, enable or upgrade a special action, make"
            " workforce from androids, make a construction material global; ReduceConstructionCost is in the list and no"
            " asset uses it.",
            "A building effect works through the same upgrade blocks as buffs: FactoryUpgrade (the output factor in percent,"
            " an optional boost), PopulationUpgrade and ModuleLimitUpgrade; BuildingEffect names the industry"
            " (AffectedIndustry) or the objects (AffectedObjects: a building or an UpgradePool).",
            "An UpgradePool (8) is a list of buildings, units or levels an effect applies to (for example all"
            " employees of three regions).",
            "The laboratory's object menu has a frame asset of its own (ObjectmenuLaboratoryFrame).",
            "Dominance and sector effects use the same blocks: BuildingEffect and PopulationUpgrade stand on 259 effect"
            " assets (150 dominance, 63 permanent sector and 28 science building effects, 18 more).",
        ),
    ),
)
