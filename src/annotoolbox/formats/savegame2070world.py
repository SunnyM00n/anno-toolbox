"""What 2070's savegames hold per island and player besides the money: the warehouses' goods and items, and the player's
used items and upgrades (``docs/apps/save-editor.md``, "Anno 2070 in detail"). ``warehouses`` and ``unlocks`` read,
``set_stock`` is the one edit (a good's tons in one warehouse); the container and the money are ``savegame2070``.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass

from . import savegame2070
from .isd2070 import SNode
from .savegame2070 import CSave2070Error, SSave2070

TON = 1000  # a warehouse amount is thousandths of a ton
CAPACITY_EXTRA = (
    10_000  # measured: a good's stock is at most the warehouse's m_storage plus 10 t (1,972 stocks of 15 saves)
)
WAREHOUSE = "Warehouse"  # then the player: one node per player in an island's record
_PRODUCT = re.compile(r"[A-Za-z][A-Za-z0-9]*")
UNLOCK_LISTS = {
    "used_items": "m_UsedItems",
    "finished_items": "m_FinishedItems",
    "profile_effects": "m_playerProfileEffects",
}


@dataclass(frozen=True)
class SWarehouse:
    """One player's store on one island: ``goods`` product tag -> thousandths of a ton (a good with none is not stored),
    ``items`` the GUIDs of the items in stock."""

    island: int
    island_name: str
    player: int
    capacity: int
    goods: dict[str, int]
    items: tuple[int, ...]
    has_stock: bool = (
        True  # False for a record without the goods list (the store of a ship or an empty start): not edited
    )


def _islands(tree) -> list[tuple[SNode, SNode]]:
    """``(IslandConfig, island record)`` of every island: ``WorldConfig/Islands`` alternates a ``k`` and a ``v``."""
    found = tree.nodes[0].path("WorldConfig/Islands") if tree.nodes else None
    records = [node for node in (found.children if found else []) if node.name == "v"]
    return [(cfg, record) for record in records if (cfg := record.find("IslandConfig")) is not None]


def _warehouses(record: SNode) -> list[SNode]:
    return [node for node in record.children if node.name.startswith(WAREHOUSE) and node.find("m_storage") is not None]


def _item_guids(tree) -> dict[int, int]:
    """Item id -> its asset GUID (``m_ItemManager/m_ItemMap``: a ``k`` and a ``v`` for each)."""
    found = tree.nodes[0].path("WorldManagerPreObjects/m_ItemManager/m_ItemMap") if tree.nodes else None
    return {v.int("m_Id", -1): v.int("m_GUID") for v in (found.children if found else []) if v.name == "v"}


def _stock_items(node: SNode) -> list[int]:
    """The ids of the items in a warehouse's ``m_Items`` (each ``obj`` holds a stack of ``m_ID``)."""
    items = node.find("m_Items")
    stacks = [c.path("m_ItemStack/m_Stack") for c in (items.children if items else []) if c.name == "obj"]
    return [i.int("m_ID") for stack in stacks if stack is not None for i in stack.children if i.name == "i"]


def _player(node: SNode) -> int:
    return node.int("m_PlayerID", int(node.name[len(WAREHOUSE) :] or 0))


def warehouses(save: SSave2070) -> list[SWarehouse]:
    """Every warehouse record of the save (the sea's included: a rival's start stock lies there), in file order."""
    tree = save.trees["save.sww"]
    guids = _item_guids(tree)
    out = []
    for cfg, record in _islands(tree):
        for node in _warehouses(record):
            stock = node.find("m_productsMap")
            goods = {c.name: int(c.text) for c in (stock.children if stock else []) if c.text is not None}
            items = tuple(guids.get(ident, 0) for ident in _stock_items(node))
            name = str(cfg.value("Name", ""))
            out.append(
                SWarehouse(
                    cfg.int("IslandID"), name, _player(node), node.int("m_storage"), goods, items, stock is not None
                )
            )
    return out


def known_goods(save: SSave2070) -> list[str]:
    """The product tags some warehouse of the save stocks, in the order the game lists them (the save's tag numbers)."""
    tags = save.trees["save.sww"].tags
    found = {name for house in warehouses(save) for name in house.goods}
    return sorted(found, key=lambda name: tags.get(name, 0))


def _words(node: SNode | None) -> list[int]:
    data = node.data if node is not None and node.data else b""
    whole = len(data) // 4 * 4
    return list(struct.unpack(f"<{whole // 4}I", data[:whole]))  # pattern: ok (cut to whole words)


def unlocks(save: SSave2070, player: int) -> dict[str, list[int]]:
    """The GUIDs a player's record lists: ``used_items``, ``finished_items``, ``profile_effects`` and the ``upgrades`` of
    ``m_GlobalUpgrades``; empty lists for a player without them."""
    out: dict[str, list[int]] = {key: [] for key in (*UNLOCK_LISTS, "upgrades")}
    for record in savegame2070.participants(save.trees["save.sww"]):
        if record.int("m_PlayerID", -1) != player:
            continue
        for key, tag in UNLOCK_LISTS.items():
            out[key] = _words(record.find(tag))
        upgrades = record.path("m_GlobalUpgrades/m_Upgrades")
        out["upgrades"] = [i.int("m_UpgradeGUID") for i in (upgrades.children if upgrades else []) if i.name == "i"]
    return out


def _stock_node(save: SSave2070, island: int, player: int) -> SNode:
    for cfg, record in _islands(save.trees["save.sww"]):
        for node in _warehouses(record):
            stock = node.find("m_productsMap")
            if cfg.int("IslandID", -1) == island and _player(node) == player and stock is not None:
                return stock
    raise CSave2070Error(f"the save has no goods list of player {player} on island {island}")


def stock_limit(house: SWarehouse) -> int:
    """The most whole tons of one good the app writes into a warehouse: its capacity and the measured extra."""
    return (house.capacity + CAPACITY_EXTRA) // TON


def _check_stock(houses: dict, goods: set[str], island: int, player: int, product: str, tons: int) -> None:
    if not _PRODUCT.fullmatch(product) or product not in goods:
        raise CSave2070Error(f"{product} is not a good the save stocks anywhere")
    house = houses.get((island, player))
    if house is None or not house.has_stock or not 0 <= tons <= stock_limit(house):
        limit = stock_limit(house) if house else 0
        raise CSave2070Error(
            f"{tons} t of {product} are outside 0..{limit} in player {player}'s store on island {island}"
        )


def _put(stock: SNode, tags: dict[str, int], product: str, tons: int) -> None:
    found = next((c for c in stock.children if c.name == product), None)
    if found is None and tons:
        later = next(
            (i for i, c in enumerate(stock.children) if tags.get(c.name, 0) > tags.get(product, 0)), len(stock.children)
        )
        stock.children.insert(later, SNode(product, text=str(tons * TON)))
    elif found is not None and tons:
        found.text = str(tons * TON + int(found.text or 0) % TON)
    elif found is not None:
        stock.children.remove(found)


def set_stocks(save: SSave2070, changes: dict[tuple[int, int, str], int]) -> SSave2070:
    """Whole tons of goods, ``(island, player, product tag)`` -> tons, in one pass over a copy. The stored fraction is
    kept; 0 removes the good (the game stores none); a good the store lacks goes where the save's tag numbers put it.
    Every change is checked first: a product no warehouse of the save stocks, a store without a goods list or an amount
    above ``stock_limit`` refuses the whole edit."""
    houses = {(h.island, h.player): h for h in warehouses(save)}
    goods = set(known_goods(save))
    for (island, player, product), tons in changes.items():
        _check_stock(houses, goods, island, player, product, tons)
    edited = savegame2070.copied(save)
    tags = edited.trees["save.sww"].tags
    for (island, player, product), tons in changes.items():
        _put(_stock_node(edited, island, player), tags, product, tons)
    return edited


def set_stock(save: SSave2070, island: int, player: int, product: str, tons: int) -> SSave2070:
    """One good's whole tons in a player's warehouse on an island (``set_stocks``)."""
    return set_stocks(save, {(island, player, product): tons})
