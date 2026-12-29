"""The diving bell and treasure map systems of 1800's reference sheet (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "diving-bell",
        "diving",
        "The diving bell: the ship that dives, the treasure objects it picks up, the sonar that finds them and the quest "
        "lines that use them",
        features=(
            SSelector("DivingBellShip"),
            SSelector("DivingBellObject"),
            SSelector("A7_QuestDivingBellGeneric"),
            SSelector("A7_QuestDivingBellSonar"),
            SSelector("FlotsamFeature"),
        ),
        tags=(
            "DivingBell",
            "MaxPickupDistance",
            "TreasureType",
            "TreasureVisibility",
            "ConditionQuestDivingBell",
            "SpawnedTreasureGround",
            "TreasureItem",
            "DistanceToTreasure",
            "AddScrapToTreasure",
            "DivingBellUpgrade",
            "DivingBellAllocationWeightUpgradeKey",
            "DivingBellPickupTimeUpgradeKey",
            "DivingBellRarityWeightUpgradeKey",
            "DivingBellScrapAmountLevelUpgradeKey",
            "DivingScrapAmountLevelNeeded",
            "DivingBellShipReplacementOffered",
            "DivingBellUsed",
            "DivingVessel",
            "Sonar",
            "SonarDetector",
            "SonarEffect",
            "SonarRepeat",
            "DisableSonarDebugVisuals",
            "SonarQuestPoolList",
            "IconDivingBellOpenWater",
            "TextDivingBellOpenWater",
            "OnScreenTextAsDivingBellReward",
            "SunkenTreasure",
            "SunkenTreasures",
            "SunkenTreasureQuest",
            "Flotsam",
            "FlotsamNoRadius",
            "SpawnsFlotsam",
            "DefaulFlotsamWater",
            "DefaultFlotsamLand",
            "ItemReplacementPools",
        ),
        kinds=("quest-diving-bell", "unit-trade-ship", "world-object", "buff-vehicle", "item-vehicle", "item-active"),
        facts=(
            "The diving bell is a ship: DivingBellShip (3 assets: the 'Diving Vessel' and two others) is a full ship (a"
            " walking speed of 6, a socket allocation 'Ship;SteamShip;Tradeship;DivingVessel', 3 sockets and 6"
            " slots) with a DivingBell block (a pickup distance of 8) and an item replacer; its upgrades are 242 assets"
            " (131 vehicle buffs, 60 vehicle items, 51 ship specialists).",
            "What it finds: DivingBellObject (8 assets: quest treasure, flotsam) is an item container with a treasure type"
            " (7) and a visibility (5); the quests spawn them on a treasure ground (162 quest assets) near a treasure item"
            " (181 assets) at a distance (56) and add scrap to it (79).",
            "Three quest templates drive it: A7_QuestDivingBellGeneric (28 quests), A7_QuestDivingBellSonar"
            " (103: scanning the seas with the Fessenden Oscillator, an active item with a detector of 350 range and a"
            " pulse effect) and A7_QuestDivingBellTreasureMap (50; see treasure-maps). 182 quest assets carry the condition"
            " ConditionQuestDivingBell.",
            "Item keys tune it: the allocation weight, the pickup time, the rarity weight and the scrap amount level; the"
            " reward pools check a scrap amount level (4); a statistics line counts bell uses.",
            "Flotsam is the open-water cousin: FlotsamFeature (one asset) holds the default flotsam on water and on land, and"
            " 403 assets name a flotsam (quest items 293, items with an interface 87); two trade ships carry a no-radius flag.",
        ),
    ),
    SSystem(
        "treasure-maps",
        "diving",
        "Treasure maps: the items that start a treasure quest in a session, the map's quality and hint, and the quest "
        "kind that shows the dig",
        features=(SSelector("A7_QuestDivingBellTreasureMap"), SSelector("TreasureMapScene")),
        tags=(
            "TreasureMapQuest",
            "TreasureSessionOrRegion",
            "ActionStartTreasureMapQuest",
            "ShowTreasureMapButton",
            "TreasureMapHint",
            "RarityToMapQuality",
            "MapQuality",
            "Treasure",
        ),
        kinds=("quest-diving-bell", "item-quest", "item-fluff", "world-session"),
        facts=(
            "A treasure map is an item: 48 items with an interface carry an action ActionStartTreasureMapQuest that names"
            " the quest to start (TreasureMapQuest) and the session or region it is valid in (TreasureSessionOrRegion).",
            "The quest is A7_QuestDivingBellTreasureMap (50 assets; 48 show the map button, 47 measure a distance to the"
            " treasure); it is an ordinary quest asset with the bell's treasure fields (a treasure item, a treasure ground,"
            " scrap).",
            "The scene maps an item's rarity to a map quality (Epic to Medium, Legendary to High); 8 sessions and regions"
            " hold a treasure map hint (6 of them in South America).",
            "The minimap has a treasure marker and the quest book a sunken treasure entry; story lines (an old trader's"
            " quest chain has a good and a bad variant) use the same quest kind.",
        ),
    ),
)
