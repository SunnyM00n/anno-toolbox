"""The airship system of 1800's reference sheet: the airships and war airships, the airship platform and its modules
(docs/reference/asset-patterns.md, "Anno 1800"). 1800 only."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "airships",
        "airships",
        "Airships: the airships and war airships with their bombarder and item replacer, the airship platform with its post, "
        "item transfer and workforce transfer modules, the points and the military feature",
        features=(
            SSelector("AirShip"),
            SSelector("WarAirShip"),
            SSelector("AirshipPlatform"),
            SSelector("AirshipPlatformModuleItemTransfer"),
            SSelector("AirshipPlatformModuleWorkforceTransfer"),
            SSelector("AirshipPlatformPostModule"),
            SSelector("AirshipPostFreeModule"),
        ),
        ui_features=(),
        tags=(
            "Bombarder",
            "ItemReplacer",
            "ItemReplacementPools",
            "AirShipPoints",
            "MilitaryAirShipPoints",
            "MetaItemStorageAccess",
            "ProvidedStorageAmount",
            "BombardmentAmmo",
            "BombardmentProjectile",
            "BombardementProjectiles",
            "BombardementTargetModes",
            "BombardierAirship",
            "HunterAirship",
            "Airship",
            "AirshipCombat",
            "AirshipTrade",
            "AirshipFactor",
            "AirshipScore",
            "AirshipDropDamageMessage",
            "AirshipDropPositiveEffectMessage",
            "PerkAirship",
            "BlockAirshipHangar",
            "EstimatedTimeForDockingAirships",
            "FireBombardment",
            "Craftable",
            "CraftingTime",
        ),
        kinds=("unit-airship", "unit-war-ship", "unit-projectile"),
        facts=(
            "An airship is a ship (AirShip, 27: the same frame as a trade or war ship, with Craftable and a crafting time) that"
            " carries a Bombarder block (the number of shafts, at most six) and an ItemReplacer (it replaces the dummy items of"
            " a collectable with a real reward from a pool, by a scrap amount level); a war airship (8) adds the Attacker.",
            "The platform (AirshipPlatform, 3) is a warehouse with loading piers and a module owner; its modules are the post"
            " (3, with a free variant), the item transfer (2: MetaItemStorageAccess, a provided storage amount that is the"
            " account's) and the workforce transfer (see the workforce system).",
            "The military feature names the bombard projectiles and target modes and the airship roles (bombardier, hunter);"
            " ammunition products name their bombardment projectile (5); airship points and military airship points score the"
            " fleet for the highscore and the AI; the influence feature prices airship combat and trade.",
            "A fire can be started by a bombardment (FireBombardment in the general incident configuration).",
        ),
    ),
)
