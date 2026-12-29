"""The military system of 2070's reference sheet: the war units, the buildings and turrets that shoot, the fight items.

A weapon is the ``Combat`` block of the unit or building that carries it (range, damage per second, the layers it
shoots at, the damage per target type); a projectile asset holds only the model and the projectile type. The
fleet cap, the neutral decay and the patrol distances are sections of the base game's balancing. Nothing here was run in
the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "military",
        "military",
        "Military: the war ships, submarines and flying units, the military buildings and turrets, the airfields and"
        " their fuel, the projectiles, the fleet cap and the items that fight, shield, hide, board or mine",
        features=(
            SSelector("WarShip"),
            SSelector("SubmarineWarship"),
            SSelector("FlyingWarShip"),
            SSelector("FlagShip"),
            SSelector("FlyingGlobalEnemyWarShip"),
            SSelector("SupporterShip"),
            SSelector("Submarine"),
            SSelector("ScannerSubmarine"),
            SSelector("FlyingScannerShip"),
            SSelector("FlyingShip"),
            SSelector("MilitaryBuilding"),
            SSelector("ThirdpartyMilitaryBuilding"),
            SSelector("MobileMilitaryTurret"),
            SSelector("Airfield"),
            SSelector("AirportBuilding"),
            SSelector("Projectile"),
            SSelector("SeaMine"),
            SSelector("MilitaryBuildingUpgradeItem"),
            SSelector("VehicleUpgradeItem"),
            SSelector("ShieldItem"),
            SSelector("EMP"),
            SSelector("ExplosionItem"),
            SSelector("SeaMineItem"),
            SSelector("UnderwaterBomb"),
            SSelector("HijackerItem"),
            SSelector("HijackerStealFriendlyItem"),
            SSelector("WhiteFlagItem"),
            SSelector("LetterOfMarqueItem"),
            SSelector("MissileDefenseItem"),
            SSelector("StealthItem"),
            SSelector("GhostStealthItem"),
            SSelector("StealthDetectionItem"),
            SSelector("GhostDetectionItem"),
            SSelector("SpawnDroneItem"),
            SSelector("RepairVehicleUpgradeItem"),
            SSelector("RepairBuilding"),
            SSelector(
                "DefaultValues",
                "^game:(Balancing/(Military|PatrolEnemyWatchDist|PatrolEnemyFollowDist|PatrolHelpDist|FuelRefillRate"
                "|NeutralBuildingsDamagePerMinute|DroneFollowRadius|EscortGroup[A-Za-z]+)$"
                "|Combat/|Airfield/|BallisticObject/|Ship/(ShipClaimNeeded|DamageFactor|LoadDamageCap|Destruction[A-Za-z0-9]*)$"
                "|Hitpoints/(OnDamageRepairDelay|FireDamagePerMinute|HitpointType)$|Flying/)",
            ),
            SSelector(
                "DefaultValues",
                "^features:(CombatUpgrade/|HitpointUpgrade/|ShipRepairUpgrade/|AirShipUpgrade/|ExplosionBalancing/"
                "|Hijacker/|Stealth/|SupportFleetAction/|SeaMine/|SpecialAction[A-Za-z]+/|ShipUpgrade/LoadDamageCap$)",
            ),
            SSelector("DefaultValues", "^ai:Military/"),
            SSelector(
                "DataSetItem",
                "^(CombatType|ProjectileType|MilitaryStrength)/|^GameAction/(WhiteFlag|LetterOfMarque|Hijacker|SupportFleet"
                "|Stealth|CreateSeaMine|SeaMine|SpawnDrone|EMP|StealthDetection|GhostStealth|ShipExplosion)$"
                "|^PlayerFlag/(WarImpossible|NotAttackable|CityNotAttackable|DisableAirshipAttack|RepairVehicles)$"
                "|^ShipState/(WhiteFlag|LetterOfMarque|AirshipFuelLow)$|^ObjectFlag/(NotHijackable|NoEmpTarget"
                "|DestroyByExplosion)$|^ItemType/(Hijacker|WhiteFlag|LetterOfMarque|Stealth|MissileDefense|SeaMine)$",
            ),
        ),
        tags=(
            "Combat",
            "CombatDamageEfficiency",
            "AttackAngles",
            "AttackLayer",
            "ActiveLayers",
            "AttackRange",
            "AttackSpeed",
            "DamagePerSecond",
            "FixedTargetDistance",
            "CombatUpgrade",
            "BallisticObject",
            "ProjectileType",
            "ShipClaimNeeded",
            "ShipClaimBase",
            "ShipClaimMax",
            "ShipClaimResidentPrecondition",
            "Flying",
            "FlyHeight",
            "FuelConsumptionRate",
            "Airfield",
            "MaximumFuelStorage",
            "UsedFuelReturnLevel",
            "NoFuelDowngrade",
            "FuelRefillRate",
            "RepairShips",
            "RepairRadius",
            "SelfHealingPointsPerMinute",
            "HealingPointsPerMinute",
            "OnDamageRepairDelay",
            "DestructionConfig",
            "DestructionConfig_Front",
            "DestructionConfig_Back",
            "NeutralBuildingsDamagePerMinute",
            "PatrolEnemyWatchDist",
            "PatrolEnemyFollowDist",
            "PatrolHelpDist",
            "Hijacker",
            "OnlyStealCargo",
            "Stealth",
            "StealthRadius",
            "ExplosionBalancing",
            "ExplosionDamage",
            "TimeToExplosion",
            "SeaMine",
            "UnderwaterSeaMineObject",
            "ShieldEnergy",
            "SupportFleetPerLevel",
            "DroneGUID",
        ),
        kinds=(
            "unit-warship",
            "unit-aircraft",
            "unit-submarine",
            "unit-projectile",
            "building-military",
            "building-third-party",
            "item-combat",
            "item-stealth",
            "item-vehicle",
            "building-harbor",
            "upgrade-global",
        ),
        facts=(
            "The armed units are WarShip (25 assets: the player's battleship (20061) and hovercraft (20028), the pirates'"
            " and the Raider's ships in Easy, Medium and Hard, the start ship), SubmarineWarship (7), FlyingWarShip (8: the"
            " Techs' chopper, takeover plane and heavy bomber and five combat drones), FlagShip (3, the Raider's),"
            " FlyingGlobalEnemyWarShip (3) and the supporter ship (40000110, no weapon, it repairs); Submarine (15),"
            " ScannerSubmarine (3), FlyingScannerShip (3) and FlyingShip (9) are the unarmed boats and aircraft.",
            "A weapon is the Combat block of the carrier: AttackRange, DamagePerSecond, AttackSpeed and up to five AttackAngles;"
            " the battleship has 800 hit points, 10 damage per second (file value 40960), range 29 tiles (118784) and"
            " needs 10 claim points (40960); the chopper has 300 hit points, 7 damage per second, range 15 and 5 claim"
            " points; the Techs' submarine 350 hit points, 8 damage per second, range 18 and 8 claim points; the values"
            " are stored 4096 times.",
            "CombatDamageEfficiency names the percent per target type, the five CombatType items CivilBuilding, Ship,"
            " MilitaryBuilding, Submarine and Airship (the default section holds 100 for each); the assets that name a type:"
            " Ship 26, CivilBuilding 23, MilitaryBuilding 23, Airship 15 and Submarine 5.",
            "AttackLayer says what a weapon hits, a list of Water, Air and UnderWater: Water and Air on 21 assets, all"
            " three on 12, Water alone on 10, Air alone on 7, UnderWater and Water on 5 and UnderWater alone on one; a"
            " weapon names its layers again in AttackAngles (ActiveLayers).",
            "The fleet cap is the balancing section Military: ShipClaimBase 10, ShipClaimMax 600 and"
            " ShipClaimResidentPrecondition (Ecos and Tycoons 30, 50, 73 and 100 residents by level, Techs 18, 95 and"
            " 133); each ship names ShipClaimNeeded, the section Ship defaults it to 4096 (one point).",
            "Patrol and help distances are balancing values (PatrolEnemyWatchDist 25 tiles, PatrolEnemyFollowDist 40,"
            " PatrolHelpDist 30, stored 4096 times); the section Hitpoints holds OnDamageRepairDelay 10000 ms; every"
            " neutral building type loses 200 hit points a minute (NeutralBuildingsDamagePerMinute, 16 types).",
            "Two MilitaryBuilding assets (the underwater defence battery and the defence platform), five"
            " ThirdpartyMilitaryBuilding (four of the pirates' cannons, two of them the destroyed ones, and cannon_father)"
            " and six MobileMilitaryTurret (anti-aircraft site, harbour defence turret, advanced defence turret and their"
            " three relocation twins) shoot; all eight WarehouseWithGuns carry a Combat block and two hold a weapon.",
            "Five Airfield assets (three sizes, two of them twice) hold MaximumFuelStorage 10000 (two), 20000 (one) and"
            " 30000 (two); the airport building (10127) repairs in RepairRadius; the Airfield defaults are"
            " UsedFuelReturnLevel 25 and NoFuelDowngrade 0, the balancing's FuelRefillRate is 5000;"
            " FuelConsumptionRate is on 3 FlyingWarShip and 15 VehicleUpgradeItem assets.",
            "17 Projectile assets hold a model (Ghost) and a BallisticObject block; nine name a ProjectileType (Homing 4,"
            " Arc 2, Nukular, Torpedo, Bomb); the dataset ProjectileType has seven items (Straight, Arc, Homing, Nukular,"
            " Torpedo, Bomb, Artillery); no projectile asset holds a damage or a range.",
            "A ship or aircraft has ItemContainer sockets (All 1, 2 or 4: 13 of 18 sockets-holders among the war ships,"
            " submarines and flying warships have 2); 151 VehicleUpgradeItem assets are the ship items (CombatUpgrade"
            " blocks: DamagePerSecond 48, AttackRange 6) and 22 MilitaryBuildingUpgradeItem the turret items.",
            "The fight items are assets of their own: 6 ShieldItem, 6 EMP, 6 ExplosionItem (the detonators), 6 SeaMineItem"
            " with 2 SeaMine objects, 2 UnderwaterBomb, 9 HijackerItem and 5 HijackerStealFriendlyItem (Hijacker"
            " DamageMultiplier and HitpointMultiplier, default 6144 = 1.5), 6 WhiteFlagItem, 4 LetterOfMarqueItem, 3"
            " MissileDefenseItem, 9 StealthItem, 4 GhostStealthItem, 6 StealthDetectionItem, 2 GhostDetectionItem, 5"
            " SpawnDroneItem and 4 RepairVehicleUpgradeItem.",
            "The data holds the weapons, the layers, the cap and the items; how a shot is resolved, how the damage"
            " factor scales a hit are not in any asset.",
        ),
    ),
)
