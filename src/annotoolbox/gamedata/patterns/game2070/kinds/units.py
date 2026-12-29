"""The unit kinds of 2070's asset sheet: ships, submarines, aircraft, shots, animals and residents on foot.

One kind per class of unit template; ships, submarines and aircraft are each a template family
(docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "units"

KINDS = (
    kind(
        "unit-trading-ship",
        AREA,
        "a trading ship and the neutral ships",
        "TradingShip",
        "BlackMarketShip",
        "SupporterShip",
        "FeedbackShip",
    ),
    kind("unit-warship", AREA, "a warship or a flagship", "WarShip", "FlagShip"),
    kind(
        "unit-submarine", AREA, "a submarine, armed or a scanner", "Submarine", "SubmarineWarship", "ScannerSubmarine"
    ),
    kind(
        "unit-aircraft",
        AREA,
        "an airship, a cargo lifter or an armed aircraft",
        "FlyingShip",
        "FlyingWarShip",
        "FlyingGlobalEnemyWarShip",
        "FlyingScannerShip",
        "CargoLifter",
    ),
    kind(
        "unit-simple",
        AREA,
        "a unit with no ship rules: a drone, a transporter, a mover",
        "SimpleUnit",
        "SimpleAIUnit",
        "SimpleKIObject",
        "SimpleTransporter",
        "SimpleFlyingUnit",
        "SimpleFlyingFeedbackUnit",
    ),
    kind(
        "unit-quest-roamer",
        AREA,
        "a unit a quest hides or moves",
        "QuestRoamerUnit",
        "FlyingQuestRoamerUnit",
        "UnderWaterQuestRoamerUnit",
    ),
    kind(
        "unit-projectile",
        AREA,
        "a shot, a mine or a bomb",
        "Projectile",
        "SeaMine",
        "UnderwaterBomb",
        "LongDistanceRockets",
    ),
    kind(
        "unit-animal",
        AREA,
        "an animal, a herd or a swarm spawner",
        "Wateranimal",
        "Bird",
        "HerdMember",
        "AnimalHerd",
        "BoidSpawner",
    ),
    kind("unit-treasure-hunter", AREA, "the treasure hunter", "TreasureHunter"),
    kind("unit-resident", AREA, "a resident on foot, talking or not", "Resident", "TalkingResident"),
)
