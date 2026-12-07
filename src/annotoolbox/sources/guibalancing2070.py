"""2070's GUI balancing tables read from the balancing: icons by name, the raw materials' order, the population that
reaches each intermediate level and the names of the asset categories.

``icon_tables(tree)``, ``resource_order(tree)`` and ``category_texts(tree)`` read the install's balancing files, the
add-on's over the base game's; ``icon_pairs`` and ``sorted_levels`` read one file's text (docs/ui/2070/info-bar.md).
"""

from __future__ import annotations

import re

from . import balancingfiles

ICON_BLOCKS = ("FertilityIconGUID", "ResourceIconGUID", "ProductIconGUID")
_PAIR = re.compile(r"<(\w+)>\s*<icon>(\d+)</icon>\s*</\1>")
_NAMED = re.compile(r"<(\w+)>\s*<Name>(\d+)</Name>\s*</\1>")
ASSETS = "data/config/game/assets.xml"  # the groups that register an asset category: name, GUID, the same name again
_CATEGORY_GROUP = re.compile(r"<Group>\s*<Name>(\w+)</Name>\s*<GUID>(-?\d+)</GUID>\s*<AssetCategory>\1</AssetCategory>")


def icon_pairs(body: str) -> dict[str, int]:
    """The ``<Name><icon>N</icon></Name>`` entries of a table's body; an entry with icon 0 is left out."""
    return {name: int(icon) for name, icon in _PAIR.findall(body) if int(icon)}


def icon_tables(tree) -> dict[str, dict[str, int]]:
    """The icons of the fertilities, raw materials and goods by name (``ICON_BLOCKS``)."""

    def parse(text: str) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for block in ICON_BLOCKS:
            out[block] = {}
            for match in re.finditer(rf"<{block}>(.*?)</{block}>", text, re.S):
                out[block].update(icon_pairs(match.group(1)))
        return out

    merged: dict[str, dict[str, int]] = {block: {} for block in ICON_BLOCKS}
    for _, got in balancingfiles.load(tree, parse):
        for table_name, entries in got.items():
            merged[table_name].update(entries)
    return merged


def resource_order(tree) -> list[str]:
    """``ResourceOrder``: the raw materials in the order the resource strip lists them (the last balancing that has a
    list of them, the add-on's over the base game's)."""
    order: list[str] = []
    for _, got in balancingfiles.load(
        tree, lambda text: re.findall(r"<ResourceOrder>(.*?)</ResourceOrder>", text, re.S)
    ):
        for block in got:
            names = re.findall(r"<Item>\s*<Type>(\w+)</Type>\s*</Item>", block)
            if names:
                order = names
    return order


def category_texts(tree) -> dict[int, int]:
    """Asset category -> the text id of its name (``Object/AssetCategory`` of an asset is the GUID of a category group of
    ``assets.xml``; the balancing's ``AssetCategoryNames`` names that group's text: "Produktionsgebäude")."""
    names: dict[str, int] = {}
    for _, got in balancingfiles.load(tree, _category_names):
        names.update(got)
    text = balancingfiles.read_text_or_empty(tree, ASSETS, left_out="the asset categories' names are not read")
    guids = {name: int(guid) for name, guid in _CATEGORY_GROUP.findall(text)}
    return {guids[name]: ident for name, ident in names.items() if name in guids}


def _category_names(text: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for block in re.findall(r"<AssetCategoryNames>(.*?)</AssetCategoryNames>", text, re.S):
        out.update((name, int(ident)) for name, ident in _NAMED.findall(block))
    return out


def sorted_levels(text: str) -> dict[str, list[tuple[int, str]]]:
    """``SortedLevels``: population level (``Ecos1``) -> (residents, intermediate level reached with them)."""
    match = re.search(r"<SortedLevels>(.*?)</SortedLevels>", text, re.S)
    out: dict[str, list[tuple[int, str]]] = {}
    for level, body in re.findall(r"<((?:Ecos|Tycoons|Techs)\d)>(.*?)</\1>", match.group(1) if match else "", re.S):
        out[level] = [
            (int(residents), name)
            for residents, name in re.findall(
                r"<ResidentCount>(\d+)</ResidentCount>\s*<IntermediateLevel>(\w+)</IntermediateLevel>", body
            )
        ]
    return out
