"""2070's build menu data as the balancing holds it: the factions, tabs, group boxes and entries of ``BuildmenuFrame``.

``read_menu(tree)`` is the entry (the last balancing that holds a whole menu wins); ``parse(text)`` reads one file.
(docs/ui/2070/build-menu.md)
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass, field

from . import balancingfiles
from .assetdb import number

FACTION_OF_TAG = {
    "Eco": "Ecos",
    "Tycoon": "Tycoons",
    "Tech": "Techs",
}  # BuildingFaction keys (singular) -> our faction names
BLOCK = re.compile(r"<BuildmenuFrame>.*?</BuildmenuFrame>", re.S)


@dataclass
class SMenuItem:
    guid: int
    visible: str = ""  # VisibleFromIntermediatelevel: shown from this level on, else with its tab
    members: list[int] = field(default_factory=list)  # Tier2 of its chain: suppliers, or a folder's buildings
    tooltip: int = 0  # BuildButtonTooltip: a folder's name ("Eco Executive Underwater production")
    plan: int = 0  # a blueprint's construction plan item (2070 GUID)
    chain: list[list[int]] = field(default_factory=list)  # its chain's tiers 2..4 (2070 GUIDs), as 2070 draws it


@dataclass
class SMenuGroup:
    key: str  # Production, Public, Special, Infrastructure, Harbour, DisasterControl, Ornamental1 ...
    name: int  # text GUID (BuildingConstructionGroup), 0: none
    items: list[SMenuItem] = field(default_factory=list)


@dataclass
class SMenuCategory:
    key: str  # Others, Level1 .. Level4, Ornamental
    visible: str = ""  # TabVisibleFromIntermediate
    icon: int = 0  # 2070 icon GUID (BuildmenuCategoryInfo)
    tooltip: int = 0
    groups: list[SMenuGroup] = field(default_factory=list)


@dataclass
class SMenuFaction:
    faction: str  # Ecos, Tycoons, Techs
    visible: str = ""  # FactionTabVisibleFromIntermediate
    categories: list[SMenuCategory] = field(default_factory=list)


@dataclass
class SMenu2070:
    factions: list[SMenuFaction] = field(default_factory=list)
    source: str = ""  # the balancing file it was read from
    blueprints: list[SMenuItem] = field(default_factory=list)  # buildings only a construction plan item offers


def _children(node: ET.Element, path: str) -> list[ET.Element]:
    found = node.find(path)
    return list(found) if found is not None else []


def _item(node: ET.Element) -> SMenuItem:
    members: list[int] = []
    for building_node in node.iterfind("Tier1/Item/Tier2/Item/Building"):
        if (guid := number(building_node.text)) and guid not in members:
            members.append(guid)
    tiers: list[list[int]] = [[], [], []]
    for depth, path in enumerate(
        ("Tier1/Item/Tier2/Item", "Tier1/Item/Tier2/Item/Tier3/Item", "Tier1/Item/Tier2/Item/Tier3/Item/Tier4/Item")
    ):
        for item_node in node.iterfind(path):
            if (guid := number(item_node.findtext("Building"))) and guid not in tiers[depth]:
                tiers[depth].append(guid)
    return SMenuItem(
        number(node.findtext("BuildingGUID")),
        node.findtext("VisibleFromIntermediatelevel") or "",
        members,
        number(node.findtext("BuildButtonTooltip")),
        chain=[tier for tier in tiers if tier],
    )


def _faction(node: ET.Element, names: dict[str, int]) -> SMenuFaction:
    category_info = {entry.tag: entry for entry in _children(node, "BuildmenuCategoryInfo")}
    categories = []
    for settings in _children(node, "BuildingConstructionSettings"):
        info_node = category_info.get(settings.tag)
        groups = [
            SMenuGroup(
                group_node.tag,
                names.get(group_node.tag, 0),
                [menu_item for menu_item in map(_item, group_node.iterfind("Buildings/Item")) if menu_item.guid],
            )
            for group_node in _children(settings, "GroupInfo")
        ]
        categories.append(
            SMenuCategory(
                settings.tag,
                settings.findtext("TabVisibleFromIntermediate") or "",
                number(info_node.findtext("IconGUID")) if info_node is not None else 0,
                number(info_node.findtext("Tooltip")) if info_node is not None else 0,
                groups,
            )
        )
    return SMenuFaction(FACTION_OF_TAG[node.tag], node.findtext("FactionTabVisibleFromIntermediate") or "", categories)


def parse(text: str, source: str = "") -> SMenu2070 | None:
    """The build menu of one balancing file: its last ``BuildmenuFrame`` with factions (the file also holds an
    empty default one), or None."""
    menu = None
    for match in BLOCK.finditer(text):
        node = ET.fromstring(match.group(0))
        factions = [
            faction_node for faction_node in _children(node, "BuildingFaction") if faction_node.tag in FACTION_OF_TAG
        ]
        if factions:
            names = {
                group_node.tag: number(group_node.findtext("Name"))
                for group_node in _children(node, "BuildingConstructionGroup")
            }
            menu = SMenu2070([_faction(faction_node, names) for faction_node in factions], source)
    return menu


def read_menu(tree, warn: Callable[[str], None] | None = None) -> SMenu2070 | None:
    """The build menu as the game uses it: the add-on's balancing carries a whole one over the base game's."""
    menu = None
    for path, found in balancingfiles.load(tree, parse, warn=warn):
        if found is not None:
            found.source = path
            menu = found
    return menu


def items(menu: SMenu2070):
    """(faction, category, group, item) of every entry, in 2070's order."""
    for faction in menu.factions:
        for category in faction.categories:
            for group in category.groups:
                for item in group.items:
                    yield faction, category, group, item
