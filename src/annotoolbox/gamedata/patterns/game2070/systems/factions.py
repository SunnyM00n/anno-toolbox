"""The factions and licenses system of 2070's reference sheet: the three factions, the levels that gate buildings, the license currency, the Kontor.

2070's factions are not an asset type of their own: a faction is a name in a list of intermediate levels (``IntermediateEcos``,
``IntermediateTycoons``, ``IntermediateTechs``) that buildings, items and quests need, plus the ``Faction`` records of the three
leaders. Licenses are the second entry of the ``PlayerResource`` dataset and appear as a price in the cost blocks of about 880
assets. Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "factions-licenses",
        "factions",
        "Factions and licenses: the three factions as levels and leaders, what a faction needs and unlocks, the faction "
        "joins, the license currency in every price and reward, and the Kontor warehouse chain",
        features=(
            SSelector("Faction"),
            SSelector("FactionGuru"),
            SSelector(
                "DefaultValues",
                "^game:(Balancing/(ResidentLevelToFactionMap|FactionLeader|WorldPatron|ResourceCapacity|BaseStorage|TownAcquisition|"
                "IntermediateCategory|SortedLevels|DifficultyPoints|GameCreateParameters)|GUIBalancing/Faction|"
                "PriceBalancing/(ItemMinPriceFactor|ItemMaxPriceFactor|ManPowerToGoldFactor)|BuildCost/NeedsIntermediatelevel|"
                "GameSettings/StartConditions)",
            ),
            SSelector(
                "DefaultValues",
                "^(features:(CreateLicense|EmploymentContractAction|ActivationCost|ItemBuildCost|Item/ItemFaction)|"
                "questconfig:(Reward/RewardIntermediateLevel|Preconditions/IntermediateLevelNeeded|Balancing/RewardResourceAmount))",
            ),
            SSelector(
                "DataSetItem",
                "^(Faction|FactionSelection|ItemFaction|CG_InitialFactions|CG_StartManpower|CG_StartWithWarehouse|"
                "PlayerResource|ResidentLevel|IntermediateLevel)/",
            ),
            SSelector("ResidenceBuilding"),
            SSelector("WarehouseWithGuns"),
            SSelector("CreateLicenseItem"),
            SSelector("EmploymentContractAction"),
            SSelector("EmploymentContractChoice"),
            SSelector("ResearchDummyItem"),
        ),
        tags=(
            "Licences",
            "LicenseAmount",
            "NeedsIntermediatelevel",
            "IntermediateLevelNeeded",
            "RewardIntermediateLevel",
            "StartWithIntermediatelevels",
            "FactionSelectionLocked",
            "InitialFactions",
            "StartManpower",
            "ItemFaction",
            "ResourceCapacity",
            "ResidentLevelToFactionMap",
            "FactionLeader",
            "FactionToTextMap",
            "FactionToIconMap",
            "ActivationResourceCost",
            "ItemSellPrice",
            "ItemMinPriceFactor",
            "ItemMaxPriceFactor",
            "ManPowerToGoldFactor",
            "MoneyToPay",
            "TownAcquisition",
            "ItemValue",
            "BaseStorage",
            "RewardResourceAmount",
            "RewardResources",
        ),
        kinds=(
            "ai-faction",
            "building-residence",
            "building-warehouse",
            "item-economy",
            "item-research",
            "diplomacy-action",
            "diplomacy-choice",
            "quest-mission",
            "meta-cost",
        ),
        facts=(
            "A faction is a leader record plus a family of levels: the Faction dataset is Eco, Tycoon, Tech, None; three Faction"
            " assets (Eco Leader 2330002, Tycoon Leader 2330003, Tech Leader 2330004, each stored twice, so the sheet counts six)"
            " name the faction in IngameProfile/Faction and its Ark in ArkGUID (10095, 10084, 10122), and"
            " game:Balancing/FactionLeader points at them.",
            "The three gurus (FactionGuru: Tycoon 2330018, Eco 2330027, Tech 2330028) are the World Patrons"
            " (game:Balancing/WorldPatron); the leaders and the gurus are separate assets.",
            "The levels are the IntermediateLevel dataset (88 items, 18 of them faction ones: IntermediateEcos and 1-4,"
            " IntermediateTycoons and 1-4, IntermediateTechs and 1-3, IntermediateTechsMonument1-4); the 14 home levels are the"
            " ResidentLevel dataset (EcosRuin, Ecos1-4, TechsRuin, Techs1-3, TycoonsRuin, Tycoons1-4, plus TotalResidents).",
            "game:Balancing/ResidentLevelToFactionMap has ten rows (Techs and Tycoons levels and TotalResidents: None) and no"
            " row for an Ecos level; SortedLevels lists, per home level, the intermediate levels it holds.",
            "A building needs a level through BuildCost/NeedsIntermediatelevel: 251 assets (56 farms, 41 factories, 30 ornaments,"
            " 22 field objects, 15 residences, 12 monuments and the rest); the 15 ResidenceBuilding records are 14 homes (five"
            " Ecos, five Tycoons, four Techs, the add-on's techs_genius_residence 40000006 among them), three of them ruins.",
            "The three joins are WinConditionQuest assets 4175517 (reward IntermediateEcos, needs IntermediateTycoons4),"
            " 4175518 (IntermediateTycoons, needs IntermediateEcos4) and 4175519 (IntermediateTechs, needs Intermediate3), each"
            " with MoneyToPay 10000 and ExecutionPlace PlayerArk; RewardIntermediateLevel is the field that grants a level, and"
            " 3 quests and the properties default (NoIntermediate) hold it.",
            "The setup chooses the start: CG_InitialFactions is Any, AnyPlusTechs, Both, BothPlusTechs and FactionSelection is"
            " FromMission, AlwaysEco, AlwaysTycoon, PlayerSelect; game:Balancing/DifficultyPoints scores InitialFactions Any 150,"
            " AnyPlusTechs 100, Both 50 (BothPlusTechs has no row); 14 missions name StartWithIntermediatelevels (4 campaign,"
            " 6 world event, 4 scenario) and five scenarios lock the selection.",
            "Licenses are PlayerResource/Licences beside Credits; no BuildCost, ResourceCost or MaintenanceCost block of any asset"
            " holds Licences. Licenses are paid as a price: 813 assets name TradingPrice/BasePrice/Licences (30 to 4400, median"
            " 350), 176 name ItemBuildCost/ItemResourceCost/Licences (30 to 1000) and 12 world patron actions name"
            " ActivationCost/ActivationResourceCost/Licences (50 to 400).",
            "An item sells for 80 to 120 percent of its base price (PriceBalancing ItemMinPriceFactor and ItemMaxPriceFactor,"
            " both for Credits and Licences); PriceBalancing/ManPowerToGoldFactor is 10000 and a town's items are valued at"
            " TownAcquisition/ItemValue/Licences 10 (the add-on's balancing).",
            "The start stock is game:Balancing/GameCreateParameters StartManpower (Few 250, Plenty 500; CG_StartManpower is None, Few,"
            " Plenty), which the difficulty points score as None 30 and Few 15; the stock is capped by one"
            " ResourceCapacity row (Licences 9999 from IntermediateEcos2), a stock below that level has no row.",
            "Licenses are earned from four sources: 34 Reward assets pay RewardResources Licences by category (Normal 15,"
            " Much 10, VeryMuch 9; the amount per progress level is questconfig RewardResourceAmount: EarlyGame 60, MidGame 90,"
            " LateGame 110, EndGame 140), 15 ResearchDummyItem assets name a LicenseAmount (30, 60, 90 or 120), five"
            " CreateLicenseItem generators pay CreateLicense/ResourceAmount/Licences 100, 200, 500 and 1500 (and 20 for the test"
            " item) over their EffectDuration, and nine EmploymentContractChoice assets (two License Trade actions) pay 25 to 300.",
            "The Kontor is the WarehouseWithGuns chain: warehouse 10035 (300 credits, 3000 building modules, 2000 tools,"
            " Capacity 40, radius 28, upkeep 10), warehouse2 10063 (500 credits, Capacity 50, needs Intermediate2) and warehouse3"
            " 10064 (1000 credits, Capacity 60, needs Intermediate3), chained by Upgradable/UpgradeGUID; the underwater chain"
            " 10033, 10067 and 10237 has Capacity 40, 80 and 120 and radius 15; Balancing/BaseStorage is 10.",
            "The data holds no list of a player's factions and no cost of leaving one: a faction level is reached by a resident"
            " level or granted by RewardIntermediateLevel; where the player's levels are kept no asset says.",
        ),
    ),
)
