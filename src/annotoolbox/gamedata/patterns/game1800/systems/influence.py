"""The influence, palace and hostile takeover systems of 1800's reference sheet (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "influence",
        "influence",
        "Influence: the capacity a player earns from buildings, the costs ships, modules and offices spend, and the "
        "category buffs the spent influence gives",
        features=(SSelector("InfluenceFeature"), SSelector("InfluenceTitleBuff"), SSelector("InfluencePopup")),
        ui_features=(SSelector("ResourceBarScene"),),
        tags=(
            "InfluenceConfig",
            "InfluenceCategories",
            "InfluenceCosts",
            "InfluenceCostType",
            "InfluenceCostPoints",
            "CategoryBuffs",
            "CategoryName",
            "CategoryIcon",
            "UsageTypes",
            "MinSpentInfluence",
            "MaxSpentInfluence",
            "FreeAmount",
            "SubCategoryName",
            "SubCategoryInfotip",
            "PropagandaInfotip",
            "MetaInfluence",
            "BaseInfluenceCapacity",
            "InfluenceSource",
            "InfluenceSourceUpgrade",
            "InfluenceAmount",
            "InfluenceAmounUpgrade",
            "InfluencePerModuleUpgrade",
            "InfluenceSourceInfluencePerModuleUpgrade",
            "ProvidesDifficultyInfluence",
            "SetupInfluence",
            "InfluenceDifficulty",
            "InfluenceForCompanyLevels",
            "InfluenceForEngineerSkyscraper",
            "InfluenceForInvestorSkyscraper",
            "InfluenceForInvestors",
            "InfluenceInfo",
            "InfluenceInfotip",
            "ProductInfluenceAsset",
            "InfluencePopupTitle",
            "NotEnoughInfluenceForCharterRouteText",
            "MetaResources_Influence",
            "MetaResources_InfluenceSources",
        ),
        kinds=(
            "feature-economy",
            "buff-townhall",
            "buff-other",
            "unit-trade-ship",
            "unit-war-ship",
            "unit-airship",
            "building-harbor",
            "building-module",
            "participant-profile",
            "ui-popup",
        ),
        facts=(
            "InfluenceFeature (one asset) is the whole configuration: 16 usage types, each with a free amount and a cost per"
            " unit (guild house, town hall and harbor office 1 free at 20; war ship 40 free at 0.5; defense building 35 at 1;"
            " trade ship 16 at 0.5; zoo, museum and botanic module 10 to 20 free at 10; kontor 60,000 free at 0.001;"
            " workforce transfer 2 at 15; charter routes 3 at 5; airship trade 30 and combat 20 at 0.5; the propaganda"
            " and the shares cost 1 each).",
            "The usage types are bundled into six categories (propaganda, trade, military, optimisation, culture,"
            " expansion). Each gives a buff at three levels of the influence spent in it (50 to 149, 150 to 299, 300 and"
            " more); the expansion category has nine buffs. The 48 InfluenceTitleBuff assets are such buffs (PropagandaBuff1"
            " raises the newspaper's article modifier).",
            "The cost side sits on the things that are paid for: InfluenceCostType (446 assets: culture modules 155, trade and"
            " war ships, harbor attackers) and InfluenceCostPoints (308: ships 237, harbor attackers 35, airships 22).",
            "The income side: InfluenceSource on 38 assets (residences, guild houses, culture buildings, hotel), raised"
            " by InfluenceSourceUpgrade (328 buffs, 323 of them town hall buffs) and per module by InfluencePerModuleUpgrade;"
            " MetaInfluence/BaseInfluenceCapacity is the player's base (23 profiles; 100 on the AI master profile).",
            "The difficulty sets it: the difficulty setup has an influence factor (13 setups), the balancing a value for the"
            " company levels, investors and the two skyscrapers, and nine residences provide difficulty influence.",
            "The interface is a popup (title, comment, overview and bonus captions, a flip button) and an info line in the"
            " resource bar; two static help pages (MetaResources_Influence and its sources) explain it.",
        ),
    ),
    SSystem(
        "palace",
        "influence",
        "The palace: the unique building with its modules, its five ministries with their attractiveness-gated "
        "effects, paragon levels and decrees",
        features=(SSelector("Palace"), SSelector("PalaceMinistry"), SSelector("PalaceModule")),
        ui_features=(SSelector("ObjectmenuPalace"),),
        tags=(
            "PalaceMonumentTracker",
            "BaseMinistryEffect",
            "MinistryDecree",
            "MinistryName",
            "MinistryData",
            "MinistryPicture",
            "ParagonEffects",
            "ParagonUpdateInterval",
            "AttractivenessRequiredForFirstParagonLevel",
            "AttractivenessRequiredForAnyAdditionalParagonLevel",
            "ModulesForCompanyLevelSetup",
            "AdditionalModulesForEachAdditionalCompanyLevelHigherMax",
            "AdditionalModuleCountForThisCompanyLevel",
            "BaseStreetRange",
            "AdditionalStreetRangePerModule",
            "AttractivenessBannerPalace",
            "PalaceNotification",
            "PalaceConfig",
            "CheckMinistryUnlocks",
            "ConditionPalaceUnlocks",
            "ConditionPalaceItemEquipBonusActive",
            "ConditionInPalaceRange",
            "TourismPalaceFactor",
            "AdministrationBuildings",
            "PlazaSize",
            "BlueprintModuleOption",
        ),
        kinds=("building-culture", "feature-economy", "ui-object-menu"),
        facts=(
            "The palace is one asset per game (BuildingUnique, scope game) with a ministry building unique per area; both"
            " carry a monument tracker and a maintenance of 5,000 (2,500 idle) and 1,000 (500) money in the administration"
            " buildings category. The palace's module owner offers six module types (PalaceModule, 6 assets, plaza size 1).",
            "The module count follows the company level: a base of 6, 4 more at company level 35 and 2 for each level beyond;"
            " the street range is 50 plus 2 per module.",
            "Five ministries (city, culture, productivity, service, harbor), each with a base effect that switches on at an"
            " attractiveness level (Ordinary, Curious, Pleasant, Appealing, Picturesque), a name, 25 paragon effects and five"
            " tiers of decrees (an effect container each, again gated by an attractiveness level from Pleasant to"
            " Exquisite).",
            "Paragon levels: 9,000 attractiveness for the first, 1,000 for each further one, recomputed every 15 seconds.",
            "The palace is an attractiveness source (a name in the tourism feature's list, a banner on the island) and a"
            " factor of the tourism feedback; unlock conditions test it (the palace unlocks, an equipped palace item, being in"
            " the palace's range) and the ministry unlocks.",
            "The object menu lists the ministries (name, picture, data); a notification tells of a ministry level.",
        ),
    ),
    SSystem(
        "hostile-takeover",
        "influence",
        "The hostile takeover: buying shares of an island with influence, the price terms, the AI's behavior, the "
        "military takeover beside it",
        features=(
            SSelector("HostileTakeoverFeature"),
            SSelector("HostileTakeoverNewsTracker"),
            SSelector("MilitaryFeature"),
        ),
        ui_features=(SSelector("HostileTakeoverScene"),),
        tags=(
            "HostileTakeoverEnabled",
            "HostileTakeoverLimit",
            "HostileTakeoverChanceFactor",
            "HostileTakeoverPossibleForNpc",
            "HostileTakeoverPossibleForPlayer",
            "HostileTakeoverFinishedByNpc",
            "HostileTakeoverFinishedByPlayer",
            "TakeoverMoneyCostFactor",
            "IslandSizeFactor",
            "IslandSlotFactor",
            "IslandFertilityFactor",
            "IslandTaxFactor",
            "IslandBuildingsFactor",
            "IslandSellBasePrice",
            "BuyShareCoolDown",
            "QueenSellShareDiscount",
            "QueenBuyShareDiscount",
            "ShareIncomeTaxFactor",
            "BaseSharePrice",
            "Shares",
            "BuyShares",
            "UnlockForBuyingOtherShares",
            "TakeoverIslandProbability",
            "TakeoverReward",
            "TakeoverBehaviour",
            "MilitaryTakeoverProbability",
            "SetupHostileTakeover",
            "ActionHostileTakeover",
            "TakeoverIsland",
            "SuppressTakeoverNotification",
            "BlockHostileTakeover",
            "KontorUpgradeBlockHostileTakeoverKey",
            "MainIslandTakeover",
            "SecondaryIslandTakeover",
            "StartHostileTakeover",
            "ForceTakeoverIsland",
            "TakeOverIsland",
            "TakeOverIslandPossible",
            "MilitaryTakeoverSucceeded",
            "MilitaryTakeoverFailed",
            "TakeoverCooldown",
            "TakeoverChanceStart",
            "TakeoverChanceEnd",
            "TakeoverEnd",
            "TakeoverEndWarning",
            "TakeoverWarningPercentage",
            "TakeOverBannerFlashFast",
            "TakeOverResultCooldown",
            "Islands_HostileTakeover",
            "Ships_MilitaryTakeover",
        ),
        kinds=("feature-military", "participant-profile", "game-setup", "ui-scene", "newspaper-tracker"),
        facts=(
            "HostileTakeoverFeature (one asset) is a share market: an island's price is built from its size (factor 2), its"
            " slots (5,000), its fertilities (7,500), its taxes (10) and its buildings (1); a sold share earns a tax"
            " factor of 0.3; the queen's trader buys at 0.6 and sells at 0.5; buying again waits 10 minutes; a base sell"
            " price of -3,124 and a money cost factor of 1.5 apply when a takeover is forced.",
            "Shares cost influence (the influence feature's Shares usage, a base price of 10); an AI profile has a BuyShares"
            " block with an unlock for buying others' shares, a takeover probability (7 profiles) and a takeover reward by game"
            " stage (11 profiles: item counts and reward pools for the main and for a secondary island).",
            "Switches: the difficulty setup (7 setups), a profile flag (16 profiles carry HostileTakeoverEnabled), a harbor"
            " office item that blocks it, a kontor upgrade key, and quest actions and conditions that start a takeover or hide"
            " its notification (6 quest assets).",
            "Beside it 1800 has a military takeover: MilitaryFeature (one asset) times it (a chance that starts and ends, a"
            " cooldown, an end warning, a warning percentage, banner flashing and seven notifications for the attacker, the"
            " owner and bystanders) and 22 participant message sets (PaMSy) react to it; AI profiles hold a probability for it.",
            "A scene shows the shares (income, island pick, accept and decline prompts), a news tracker has articles for nine"
            " share events and for a possible takeover (probability 100); the statistics split main and secondary islands.",
        ),
    ),
)
