"""The item systems of the reference sheet: the items and their effects and actions, the sockets and storages that hold
them, and crafting (docs/reference/asset-patterns.md, "Anno 117")."""

from __future__ import annotations

from ..patternkind117 import SSelector
from ..patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "items",
        "items",
        "Items: the item assets (specialists, captains, letters, resource packs, quest items, the profile's trophies), "
        "their rarity and niche, the effect they give, the action list of those with a panel, and the pools that hand them out",
        features=(
            SSelector("ItemBalancing"),
            SSelector("Item"),
            SSelector("ItemWithBoost"),
            SSelector("ItemWithUI"),
            SSelector("ItemQuest"),
            SSelector("HallOfFameItem"),
            SSelector("ItemFilter"),
            SSelector("ItemFilterKeywords"),
            SSelector("ItemKeywords"),
            SSelector("ItemInfotipTextFeature"),
            SSelector("ItemSearchConfig"),
            SSelector("ItemRacerPreset"),
            SSelector("Effect"),
            SSelector("RewardPool"),
            SSelector("FlotsamFeature"),
        ),
        tags=(
            "Rarity",
            "ItemType",
            "ItemGender",
            "ItemActions",
            "ItemRewardPool",
            "ItemRewards",
            "ItemLink",
            "ItemGroup",
            "ItemTrader",
            "ItemSlotUnlocks",
            "TraderRarityItemRerollCosts",
            "ItemRacerAttribute",
            "ItemSourcesText",
            "ItemTransferHandler",
            "Flotsam",
            "BarkPool",
        ),
        lua=(r"CItem", r"Item(s)?(Array|Session|Reference|Asset)", r"ItemAction", r"HallOfFame"),
        kinds=("item-effect", "item-target-pool", "item-ui", "item-quest"),
        facts=(
            "An item is an asset of one of four templates (Item 406, ItemWithBoost 140, ItemWithUI 78, ItemQuest 131),"
            " each with the Item block (rarity, niche, type, allocation, origin, flotsam and bark pool, the race preset of"
            " the hippodrome); HallOfFameItem (147) is the profile's trophy and has no Item block.",
            "What an item does is its Effect block (a scope: Radius for most, ObjectsInArea or Area; the source category"
            " Item; the buffs; the targets, an asset pool or a group of buildings); ItemWithBoost adds boost buffs that"
            " apply while a condition holds (player counters, object counts, need attributes, religion, diplomacy"
            " states), ItemWithUI a list of actions run on click (a text popup, a notification, goods added to an item"
            " container, a script) and DestroyOnClick.",
            "Rarity (Rare to Mythic, Unique, Quest, Narrative), niche (nine: agriculture to nautics) and item type (Captains,"
            " Specialist, NonSocketable) are enums; ItemBalancing (one asset) holds the icon and text of each rarity,"
            " niche and scope, and the item filter, the keyword assets and ItemSearchConfig drive the item panel's search.",
            "Items come from reward pools (a RewardPool lists items by ItemLink), from the traders' ItemRewards by price"
            " range, from festivals' ItemRewardPool and from flotsam (FlotsamFeature names the default flotsam on water"
            " and on land).",
            "A buff that raises the slots of a holder is an ItemContainerUpgrade (see item-sockets); an Effect asset (1,419)"
            " is a stand-alone effect with the same block as an item's, for example for the incidents.",
        ),
    ),
    SSystem(
        "item-sockets",
        "items",
        "Item sockets and storages: the objects that hold items (villas and guest houses with sockets, ships with slots, "
        "the island's item storage), what a buff adds, and the pickups that carry an item",
        features=(
            SSelector("ItemStorage"),
            SSelector("Collectable"),
            SSelector("VillaUrban"),
            SSelector("GuestHouse"),
            SSelector("Specialist"),
        ),
        ui_features=(SSelector("ObjectmenuGovernorVillaScene"), SSelector("ObjectmenuGuesthouseScene")),
        tags=(
            "ItemContainer",
            "ItemContainerUpgrade",
            "SocketCount",
            "SocketCountUpgrade",
            "BuffSocketCountUpgrade",
            "SocketLocationCount",
            "UnlimitedSlotCount",
            "UnlimitedStack",
            "ItemContainerObjects",
            "ItemContainerFilter",
            "SocketSound",
        ),
        lua=(r"ItemSocket", r"ItemsSocket", r"ItemBtn", r"ItemStorage"),
        kinds=(),
        facts=(
            "A holder carries an ItemContainer block (59 assets): collectables (26, the flotsam pickups), naval units (15),"
            " unit camps (9), guest houses (3, SocketCount), villas (2), specialists (2), the hippodrome and the island's"
            " item storage; a guest house sets its sockets with SocketCount.",
            "The island's item storage is one asset (ItemStorage, GUID 6000005) with unlimited slots and stacks.",
            "A ship buff (ItemContainerUpgrade, 118 buffs; SocketCountUpgrade inside) raises a holder's slots at run time;"
            " the item info tip names the buff's text and icon (BuffSocketCountUpgrade); an action of an item or a sequence"
            " names the container objects it fills (ItemContainerObjects: an object filter over a location filter).",
        ),
    ),
    SSystem(
        "crafting",
        "items",
        "Crafting: the units and ship modules that are built over time (a crafting time), the counter that counts them",
        features=(SSelector("ShipModule"), SSelector("NavalUnit"), SSelector("LandUnit")),
        tags=(
            "Craftable",
            "CraftingTime",
            "ItemCrafted",
            "CrafterConfiguration",
            "CrafterConstruction",
            "CrafterBuilding",
        ),
        lua=(r"Craft",),
        kinds=(),
        facts=(
            "A unit or a ship module is craftable when it carries a Craftable block with a CraftingTime in milliseconds"
            " (45 assets: ship modules, naval units, land units).",
            "The rival's CrafterConfiguration lists, per entry and per progress level (early game to end game), how many"
            " crafters its construction AI builds (CrafterConstruction, CrafterBuilding); ItemCrafted is a player counter"
            " (monotonic; session, region and global scope) that counts what was crafted.",
        ),
    ),
)
