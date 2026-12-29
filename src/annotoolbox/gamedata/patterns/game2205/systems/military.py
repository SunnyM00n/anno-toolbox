"""The military systems of 2205's reference sheet: the enemy groups and the special actions of the event fleets.

2205's fights are small: groups of enemy vehicles that a session spawns, and the fleet of an event session that the player
steers with special actions (docs/reference/asset-patterns.md, "Anno 2205"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "military",
        "military",
        "Military: the enemy groups, the difficulty pools that choose them, the military in a session and the goods"
        " a raid steals",
        features=(
            SSelector("MilitaryGroup"),
            SSelector("MilitaryDifficulty"),
            SSelector("MilitaryInSessions"),
            SSelector("MilitaryPointsItem"),
            SSelector("MilitaryGoodsTheft"),
        ),
        ui_features=(SSelector("InfoTip", "(?i)military"),),
        tags=(
            "MilitaryGroup",
            "Member",
            "MilitaryGroups",
            "GroupCount",
            "EnemyPools",
            "MinMilitaryLevel",
            "MinCorpLevel",
            "CallFleetDelay",
            "RepairTime",
            "DespawnGUIDsAfterLeave",
            "MilitarySpawningRule",
            "MilitaryEffectGoodsTheft",
            "MinNumberOfGroups",
            "MaxNumberOfGroups",
            "UsePatrol",
            "Groupname",
            "=ConditionMilitaryDefeated",
        ),
        kinds=("military-group", "military-difficulty", "military-rules", "unit-attacker"),
        facts=(
            "A MilitaryGroup (109) is a list of vehicles with a count each (Member: a unit and a Count); a"
            " MilitaryDifficulty (13) is a weighted list of groups plus how many of them it spawns (GroupCount).",
            "MilitaryInSessions (1) is the rule asset: three enemy pools (Weak, Challenging, Deadly), each a list of"
            " pools with the corporation level and the military level they need, the delay for calling the fleet, the"
            " repair time and the vehicles to remove when the player leaves.",
            "A military sector effect spawns groups by name near a place (MilitarySpawningRule: a group name, a least and"
            " a most number of groups, patrol or not); MilitaryGoodsTheft (2) lists the goods an occupation steals, each"
            " with a share and a weight.",
            "MilitaryPointsItem (1) is an item asset with no block of its own in the data; what a pool's military level is"
            " counted against is the engine's (open).",
            "The vehicles are the units of the sheet (unit-attacker and the others); a quest can ask that a group is"
            " defeated (ConditionMilitaryDefeated: 7, six of them counter-measure quests).",
            "A spawning rule names a group by a spawn group name of the session (Groupname: dd_e_spaceport_near,"
            " dd_e_spaceport_far, dd_e_patrol_spaceport, dd_e_patrol_islands, dd_e_warehouse and others), so the places"
            " are session data, not assets.",
        ),
    ),
    SSystem(
        "special-actions",
        "military",
        "Special actions: the actions of an event fleet, their upgrades and charges, the status effects and the vehicle"
        " and projectile upgrades",
        features=(
            SSelector("SpecialActionNuke"),
            SSelector("SpecialActionOrbitalCannon"),
            SSelector("SpecialActionPush"),
            SSelector("SpecialActionRentARafferty"),
            SSelector("SpecialActionRepair"),
            SSelector("SpecialActionShield"),
            SSelector("SpecialActionStun"),
            SSelector("SpecialActionSupport"),
            SSelector("SpecialActionUpgrade"),
            SSelector("StatusEffect"),
            SSelector("StatusEffectUpgrade"),
            SSelector("VehicleUpgrade"),
            SSelector("ProjectileUpgrade"),
        ),
        ui_features=(SSelector("InfoTip", "(?i)special action"),),
        tags=(
            "SpecialAction",
            "SpecialActionGUIOrder",
            "ReplacedSpecialAction",
            "ActionUsage",
            "ActionDescription",
            "MaxCharges",
            "UseCharges",
            "DefaultCharges",
            "ManaCost",
            "MaxDistanceToFleet",
            "MouseEffect",
            "MouseTarget",
            "LinkedRegion",
            "ActionProjectile",
            "UpgradeStats",
            "UpgradeLevels",
            "ScaleWithDifficulty",
            "ScienceSpecialActionUpgrades",
            "StatusEffectType",
            "EffectValue",
            "RepairStatusEffect1",
            "ShieldStatusEffect1",
            "ShieldStatusEffect2",
            "BarrageCount",
            "BarrageRadius",
            "OrbitalCannonBarrageCount",
            "RentARaffertyUnitGUID",
            "VehicleUpgrade",
            "ProjectileUpgrade",
            "MaxManaUpgrade",
            "MaxHitpointsUpgrade",
            "=ConditionEventSpecialActionUsed",
            "=ConditionEventSpecialActionHit",
        ),
        movies=(r"EventBriefing|EventDebriefing|EventTimer|EventVehicleBar|EventObjectmenuPlayerVehicle",),
        kinds=("special-action", "special-action-upgrade", "status-effect", "unit-upgrade", "unit-projectile"),
        facts=(
            "A special action is an asset of one of eight templates (SpecialActionNuke, OrbitalCannon, Push, RentARafferty,"
            " Repair, Shield, Stun, Support), each with the common SpecialAction block (a gui order, a description, a"
            " usage text, sounds for start, abort and execute, a delay, a region it is linked to) and a block of its own"
            " (a projectile and a barrage, a radius and a status effect, a number of units).",
            "An action costs mana (ManaCost: push and stun) or uses charges (UseCharges and MaxCharges: stun, the orbital"
            " cannon and Rent-a-Rafferty; -1 is infinite in the schema's words); the cursor must be within"
            " MaxDistanceToFleet of an event session vehicle. DefaultCharges is in the schema and no asset sets it.",
            "Six actions set LinkedRegion (Arctic); research effects hand out action upgrades"
            " (ScienceSpecialActionUpgrades, 3 effects) and the event quests ask for the use of an action"
            " (ConditionEventSpecialActionUsed: 110, 108 of them in EventQuestOptional).",
            "The levels of an action are UpgradeStats/UpgradeLevels, a list of upgrade assets (SpecialActionUpgrade, 78:"
            " each holds a value for one field, such as the delay, the mana cost, the charges, the radius or the units)."
            " UpgradeStats is not special to actions: 107 assets carry it, attacker vehicles, status effects, exploding"
            " projectiles and stationary objects among them, and ScaleWithDifficulty (48) scales the levels.",
            "The orbital cannon and Rent-a-Rafferty name an action they replace (ReplacedSpecialAction).",
            "A StatusEffect (16, named by the action and the effect: stunned, shielded, repairing, burning, frozen, haste)"
            " has a duration and a type (12 set one: Shield, Burn, Frozen, Stun, WalkSpeedFactor) with a value whose meaning"
            " depends on the type (the schema: damage or heal per second, or a speed factor); a StatusEffectUpgrade"
            " changes the value.",
            "A VehicleUpgrade (64) holds the upgrade fields of a vehicle (hitpoints in 54, damage, reload time, mana) and a"
            " ProjectileUpgrade (8) those of a projectile (damage, radius, push force and duration).",
        ),
    ),
)
