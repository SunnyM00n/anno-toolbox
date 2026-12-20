"""The military system of the reference sheet: land troops and naval ships, how they attack and are recruited, the
defensive buildings and the buffs (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "military",
        "military",
        "The military, land and naval: troops and ships, their attack types and elements, the ship modules and "
        "configurations, recruitment, camps, towers and walls, the buffs and the AI's asset groups",
        features=(
            SSelector("LandUnit"),
            SSelector("NavalUnit"),
            SSelector("UnitEquivalence"),
            SSelector("UnitFeature"),
            SSelector("UnitStatusEffect"),
            SSelector("AttackType"),
            SSelector("AttackModifier"),
            SSelector("DetachedElement"),
            SSelector("LinkedElement"),
            SSelector("ShipConfiguration"),
            SSelector("ShipModule"),
            SSelector("ShipModuleConfig"),
            SSelector("ShipModuleBuffData"),
            SSelector("ShipBuff"),
            SSelector("TroopBuff"),
            SSelector("DefenseBuildingBuff"),
            SSelector("RecruitmentBuilding"),
            SSelector("UnitCamp"),
            SSelector("MilitaryTowerUnit"),
            SSelector("MilitaryTowerUnitSpawner"),
            SSelector("MilitaryWall"),
            SSelector("MilitaryGate"),
            SSelector("MilitaryAssetGroup"),
            SSelector("GlobalMilitaryAIBalancing"),
        ),
        ui_features=(
            SSelector("ObjectmenuUnitScene"),
            SSelector("ObjectmenuRecruitmentScene"),
            SSelector("ObjectmenuDefensiveBuildingScene"),
            SSelector("ShipModulesScene"),
            SSelector("UnitBannerScene"),
            SSelector("MilitaryTakeoverScene"),
        ),
        tags=(
            "AttackType",
            "AttackModifier",
            "AttackBehavior",
            "AttackCommand",
            "ArmorType",
            "ArmorPiercingType",
            "Recruitment",
            "RecruitmentUpgrade",
            "ShipModuleOwner",
            "ShipModulesConfig",
            "ShipModules",
            "ShipHullGUID",
            "MilitaryTower",
            "MilitaryWall",
            "MilitaryScoreRating",
            "MilitaryDefensePoints",
            "UnitCampAsset",
            "DefenseUpgrade",
            "DefenseByAIFactor",
            "MilitaryAI",
            "NavalMilitaryAI",
            "MilitaryStrengthRatio",
            "AttackTargetPrio",
        ),
        lua=(
            r"LandCombat",
            r"WallManager",
            r"MilitaryManager|MilitaryTakeover|CMilitiaUnit",
            r"^rdgs\.COM(LandUnit|ShipUnit|Unit|Recruitment)",
            r"CAIMeta(Ship|Unit)Handler|CAIUnitManager",
            r"ConstructionMenu(Ships|Units|RadialUnits)Data",
            r"CMacroMapMarker(Military|Ship)Data",
        ),
        kinds=(
            "unit-land",
            "unit-naval-ship",
            "unit-ship-configuration",
            "unit-ship-element",
            "unit-ship-buff",
            "unit-attack-type",
            "unit-attack-modifier",
            "building-tower",
            "building-harbor-yard",
        ),
        facts=(
            "A land troop is a LandUnit (12 base troops such as the legionary, slinger, onager and auxilia) and a ship a"
            " NavalUnit (15); the engine draws their soldiers and weapons from elements (DetachedElement for a soldier,"
            " LinkedElement for a ship module, tower or harbor weapon) whose AttackBehaviors name an AttackType and an"
            " optional AttackModifier.",
            "AttackType (11 assets: melee, ranged, javelin ...) and AttackModifier (4: armour piercing, ignore defense) are"
            " the damage rules; an element's ArmorType and the modifier's ArmorPiercingType are the other side of them.",
            "A recruitment building carries a Recruitment block whose AssemblyOptions list the units it builds (an"
            " entry's Vehicle is a ShipConfiguration in 15 buildings and a LandUnit in 11); the"
            " shipyards are recruitment buildings of the same template, and a villa can carry the block for its militia.",
            "A naval unit is a hull plus modules: NavalUnit has ShipModuleOwner and ShipModulesConfig, a ShipConfiguration"
            " (182) names the hull (ShipHullGUID) and its ShipModules, and a ShipModule (18) is the part a buff and the"
            " ship's weapons hang on.",
            "Land troops stand in a UnitCamp (9 camp buildings); each LandUnit's actor carries a UnitCampAsset field, and a"
            " UnitEquivalence (24) groups the troops that count as one kind.",
            "UnitFeature is the one feature asset of the combat rules: the attack behavior table (per attack kind and"
            " defender type: civilian building, infantry troop, ship ...), the line of sight and the morale config.",
            "Towers, walls and gates are buildings (MilitaryTowerUnit 9, MilitaryWall 22, MilitaryGate 2); a tower's"
            " weapons are linked elements and its MilitaryDefensePoints are what the AI weighs.",
            "The buffs are three templates: TroopBuff (30) and ShipBuff (118) change a unit through the unit upgrade"
            " blocks (health, movement, maintenance, attack speed per module kind), DefenseBuildingBuff (34) changes"
            " towers and the villa.",
            "Every unit and building the AI counts carries MilitaryScoreRating; the AI reads its MilitaryAssetGroup"
            " lists (48, per difficulty) and the participant's MilitaryAI and NavalMilitaryAI blocks.",
        ),
    ),
)
