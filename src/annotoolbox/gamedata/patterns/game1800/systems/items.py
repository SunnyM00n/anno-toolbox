"""The items of 1800's reference sheet, by the building they are put into: guild house, town hall, culture, harbor office
and ship items, the item tables and the upgrade blocks every item carries (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "items-by-building",
        "items",
        "Items by building: the items of the guild house, town hall, culture buildings, harbor office and ships, the "
        "active items, the item sets and tables, and the upgrade blocks each carries",
        features=(
            SSelector("GuildhouseItem"),
            SSelector("TownhallItem"),
            SSelector("CultureItem"),
            SSelector("HarborOfficeItem"),
            SSelector("VehicleItem"),
            SSelector("ActiveItem"),
            SSelector("ItemWithUI"),
            SSelector("FluffItem"),
            SSelector("ItemSet"),
            SSelector("ItemBalancing"),
            SSelector("ItemStorage"),
            SSelector("ItemCategory"),
            SSelector("ItemFilter"),
            SSelector("ItemKeywords"),
        ),
        ui_features=(SSelector("ItemFiltersScene"), SSelector("ItemTransferScene")),
        tags=(
            "Item",
            "ItemEffect",
            "ItemAction",
            "EffectTargets",
            "BuildingDecoration",
            "AllowStacking",
            "ItemSocketSet",
            "VisualEffectWhenActive",
            "SpecialAction",
            "BuildingUpgrade",
            "FactoryUpgrade",
            "CultureUpgrade",
            "ResidenceUpgrade",
            "PopulationUpgrade",
            "ModuleOwnerUpgrade",
            "IncidentInfectableUpgrade",
            "IncidentInfluencerUpgrade",
            "VisitorHarborUpgrade",
            "ShipyardUpgrade",
            "PierUpgrade",
            "WarehouseUpgrade",
            "KontorUpgrade",
            "RepairCraneUpgrade",
            "PassiveTradeGoodGenUpgrade",
            "ItemContainerUpgrade",
            "ResourceUpgrade",
            "VehicleUpgrade",
            "TradeShipUpgrade",
            "AttackerUpgrade",
            "AttackableUpgrade",
            "ProjectileUpgrade",
            "DivingBellUpgrade",
            "ItemContainer",
        ),
        kinds=(
            "item-guildhouse",
            "item-townhall",
            "item-culture",
            "item-harbor-office",
            "item-vehicle",
            "item-active",
            "item-fluff",
            "item-table",
            "item-config",
            "buff-guildhouse",
            "buff-townhall",
            "buff-harbor-office",
            "buff-vehicle",
        ),
        facts=(
            "An item belongs to a building by its template: the guild house takes GuildhouseItem (574: the production, farm,"
            " heat, power and irrigation effects), the town hall TownhallItem (259: residents, workforce, culture), culture"
            " buildings CultureItem (351), the harbor office HarborOfficeItem (57: piers, shipyard, trade, warehouses), ships"
            " VehicleItem (60) and the player's own ActiveItem (16) and ItemWithUI (173: items with a window).",
            "Each of them has an Item block (rarity, stack size, trade price, exclusive group, set), an ItemEffect (the targets and"
            " the decoration of the affected buildings, whether it stacks), an ItemAction where it acts on use and a Buff;"
            " an item set (ItemSet, 44) groups items that give a bonus together.",
            "What an item changes is spread over one upgrade block per effect family, and every item of a kind carries all of"
            " them, empty unless it acts: the guild house item has 22 blocks (factory, building, culture, residence, population,"
            " module owner, incident, power, heat, irrigation and eco upgrades); the town hall item 14; the harbor office item"
            " 20 (pier, shipyard, kontor, warehouse, passive trade, attacker, projectile, vehicle, repair crane, resource and"
            " container); the ship item seven (vehicle, trade ship, attacker, attackable, diving bell).",
            "The tables: ItemBalancing (the item config), ItemCategory and ItemFilter (the filters of the interface),"
            " ItemKeywords (the keys that name an upgrade in a tooltip) and ItemStorage; items are made by research and crafting"
            " (the research centre system) and carry an expedition attribute (the expedition system).",
        ),
    ),
)
