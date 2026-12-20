"""The values of a 2070 save the Saves app edits (``docs/apps/save-editor.md``, "What can be written, and how"): the
credits and licences of every player and a good's tons in each player's warehouse on each island. ``fields(parsed)``
lists the rows, ``apply(parsed, changes)`` makes them; ``edits`` calls both and writes.

A row's key is ``money:<player>``, ``licences:<player>`` or ``stock:<island>:<player>:<product tag>``.
"""

from __future__ import annotations

from ..formats import savegame2070, savegame2070world
from ..infra.i18n import N_
from .edits import NUMBER, CEditError, SField
from .records import utf16

MONEY, LICENCES, STOCK = "money", "licences", "stock"


def player_names(parsed: savegame2070.SSave2070) -> dict[int, str]:
    """Player id -> name from the game's setup part (``game2.xml`` ``FactionInfos``); {} where it has none."""
    tree = parsed.trees.get("game2.xml")
    factions = tree.nodes[0].find("FactionInfos") if tree is not None and tree.nodes else None
    out = {}
    for faction in factions.children if factions is not None else []:
        name = faction.find("Name")
        out[faction.int("PlayerId", -1)] = utf16(name.data) if name is not None and name.data else ""
    return out


def _who(player: int, names: dict[int, str]) -> str:
    return f"{player} {names[player]}" if names.get(player) else str(player)


def _escaped(text: str) -> str:
    return text.replace("{", "{{").replace("}", "}}")


def _resource_rows(parsed: savegame2070.SSave2070, names: dict[int, str]) -> list[SField]:
    human = savegame2070.human_participant(parsed)
    rows = []
    for record in savegame2070.participants(parsed.trees["save.sww"]):
        player = record.int("m_PlayerID", -1)
        who = _who(player, names)
        mine = player == human
        if record.path("m_Resource/Credits") is not None:
            label = N_("saves.money_player_who") if mine else N_("saves.money_of_who")
            rows.append(SField(f"{MONEY}:{player}", label, NUMBER, savegame2070.read_money(parsed, player), who))
        licences = savegame2070.read_licences(parsed, player)
        if licences is not None:
            label = N_("saves.licences_player_who") if mine else N_("saves.licences_of_who")
            rows.append(SField(f"{LICENCES}:{player}", label, NUMBER, licences, who))
    return rows


def _stock_rows(parsed: savegame2070.SSave2070, names: dict[int, str]) -> list[SField]:
    """A row for each good a store holds, and for the human's stores also each good the save stocks anywhere (it reads
    0 where the store lacks it); a store without a goods list has none."""
    goods = savegame2070world.known_goods(parsed)
    human = savegame2070.human_participant(parsed)
    rows = []
    for house in savegame2070world.warehouses(parsed):
        place = _escaped(f"{house.island_name} ({house.island}), {_who(house.player, names)}")
        shown = goods if house.player == human else [product for product in goods if product in house.goods]
        for product in shown if house.has_stock else ():
            key = f"{STOCK}:{house.island}:{house.player}:{product}"
            tons = house.goods.get(product, 0) // savegame2070world.TON
            rows.append(SField(key, N_("saves.stock_of_who"), NUMBER, tons, f"{place}: {{wares[0]}}", wares=(product,)))
    return rows


def fields(parsed: savegame2070.SSave2070) -> list[SField]:
    names = player_names(parsed)
    return _resource_rows(parsed, names) + _stock_rows(parsed, names)


def apply(parsed: savegame2070.SSave2070, changes: dict[str, str | int]) -> savegame2070.SSave2070:
    """``parsed`` with the changed rows (keys of ``fields``) made; a row of another kind is refused."""
    stocks: dict[tuple[int, int, str], int] = {}
    for key, value in changes.items():
        kind, _, rest = key.partition(":")
        if kind == MONEY:
            parsed = savegame2070.set_money(parsed, int(value), int(rest))
        elif kind == LICENCES:
            parsed = savegame2070.set_licences(parsed, int(value), int(rest))
        elif kind == STOCK:
            island, player, product = rest.split(":", 2)
            stocks[(int(island), int(player), product)] = int(value)
        else:
            raise CEditError(f"no such value to change: {key}")
    return savegame2070world.set_stocks(parsed, stocks) if stocks else parsed
