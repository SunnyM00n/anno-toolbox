"""The unit kinds of 2205's asset sheet: vehicles, fauna, projectiles, special actions and status effects.

Everything that moves is a vehicle template on a different set of components (attack, drift, collect, cast).
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "units"

KINDS = (
    kind(
        "unit-simple-vehicle", AREA, "a vehicle with no attack: a ship or a rover of the corporation", "SimpleVehicle"
    ),
    kind(
        "unit-attacker",
        AREA,
        "an attacking vehicle of the events and the quests",
        "AttackerVehicle",
        "EscortQuestAttackerVehicle",
        "StationaryAttacker",
        "StationaryBoss",
        "SelfdestructVehicle",
    ),
    kind(
        "unit-support",
        AREA,
        "a vehicle that collects, casts, helps, spawns, constructs or shows a trade",
        "CasterVehicle",
        "HelperVehicle",
        "CollectorVehicle",
        "CommandoVehicle",
        "SpawnerVehicle",
        "ConstructionVehicle",
        "NonAttackerVehicle",
        "TradeFeedbackVehicle",
    ),
    kind(
        "unit-quest-giver",
        AREA,
        "a quest giver: a flier or a ship on Earth, a hover or a drive vehicle on the Moon",
        "QuestGiverEarthFly",
        "QuestGiverEarthShip",
        "QuestGiverMoonDrive",
        "QuestGiverMoonHover",
        "ClickableInactiveQuestGiver",
    ),
    kind("unit-upgrade", AREA, "an upgrade of a vehicle", "VehicleUpgrade"),
    kind(
        "unit-animal",
        AREA,
        "a land animal, a bird, a fish, a herd or a school",
        "LandAnimal",
        "Bird",
        "Fish",
        "FishShoal",
        "Herd",
        "AnimalGroup",
    ),
    kind("unit-inhabitant", AREA, "a walking inhabitant", "Inhabitant"),
    kind(
        "unit-projectile",
        AREA,
        "a projectile and its upgrade",
        "Projectile",
        "ExplodingProjectile",
        "ProjectileUpgrade",
    ),
    kind(
        "special-action",
        "actions",
        "a special action the fleet casts (nuke, shield, repair, stun, push, support, orbital cannon)",
        "SpecialActionNuke",
        "SpecialActionOrbitalCannon",
        "SpecialActionPush",
        "SpecialActionRentARafferty",
        "SpecialActionRepair",
        "SpecialActionShield",
        "SpecialActionStun",
        "SpecialActionSupport",
    ),
    kind("special-action-upgrade", "actions", "an upgrade of a special action", "SpecialActionUpgrade"),
    kind("status-effect", "actions", "a status effect and its upgrade", "StatusEffect", "StatusEffectUpgrade"),
)
