"""The item kinds of 1800's asset sheet: the items that sit in a building, a ship or the player's hands and the
tables that sort them (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "items"

KINDS = (
    kind("item-culture", AREA, "an item of a culture building (a work of art, an exhibit)", "CultureItem"),
    kind("item-guildhouse", AREA, "an item of the guild house", "GuildhouseItem"),
    kind("item-townhall", AREA, "an item of the town hall", "TownhallItem"),
    kind("item-harbor-office", AREA, "an item of the harbor office", "HarborOfficeItem"),
    kind(
        "item-active",
        AREA,
        "an item the player uses, with or without a window",
        "ActiveItem",
        "ItemWithUI",
        "ItemWithUICrafting",
    ),
    kind("item-vehicle", AREA, "an item a ship carries", "VehicleItem"),
    kind("item-quest", AREA, "an item a quest gives or asks for", "QuestItem", "QuestItemMagistrate"),
    kind("item-fluff", AREA, "an item with no effect", "FluffItem"),
    kind(
        "item-table",
        AREA,
        "the tables that sort and target items: sets, categories, filters, keywords, replacement and target pools",
        "ItemSet",
        "ItemCategory",
        "ItemFilter",
        "ItemKeywords",
        "KeywordFilter",
        "ItemReplacementPool",
        "ItemEffectTargetPool",
        "ItemSpecialAction",
        "ItemSpecialActionVisualEffect",
    ),
    kind(
        "item-config",
        AREA,
        "the item balancing, storage and search",
        "ItemBalancing",
        "ItemStorage",
        "ItemSearchConfig",
        "ItemInfotipTextFeature",
        "ItemTransferFeature",
    ),
)
