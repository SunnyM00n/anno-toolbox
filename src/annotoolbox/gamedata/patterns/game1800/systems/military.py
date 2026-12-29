"""The military system the games share: the war ships, the projectiles, the specialists and the buffs of a ship
(docs/system-patterns-1800.md, "The shared systems"). Nothing here was run in the game."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "military",
        "military",
        "Military: the war ships, the projectiles and mines, the ship specialists and the attack and defense blocks",
        features=(
            SSelector("WarShip"),
            SSelector("HarborBuildingAttacker"),
            SSelector("ExplodingProjectile"),
            SSelector("Projectile"),
            SSelector("Seamine"),
            SSelector("RepairCrane"),
            SSelector("VehicleBuff"),
            SSelector("ShipSpecialist"),
            SSelector("MovementFeature"),
        ),
        ui_features=(SSelector("ObjectmenuMilitary"),),
        tags=(
            "Attacker",
            "AttackerUpgrade",
            "ProjectileAsset",
            "ProjectileUpgrade",
            "Stance",
            "ShipMaintenance",
            "CommandQueue",
            "MilitaryShipPoints",
            "DefenseByAIFactor",
            "MilitaryDefensePoints",
            "DamageType",
            "Exploder",
        ),
        kinds=("unit-war-ship", "unit-projectile", "unit-specialist"),
        facts=(
            "A war ship (WarShip) carries an Attacker block with its projectile assets (ProjectileAsset), a stance and a"
            " command queue; upgrades and buffs change them (AttackerUpgrade, ProjectileUpgrade, VehicleBuff).",
            "There is no land unit and no ship configuration template; a ship is one asset.",
        ),
    ),
)
