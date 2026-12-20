"""The summary of an Anno 2070 save: the game setup, the participants with their credits, the islands with the population
of each participant, the load list's numbers (``docs/apps/save-editor.md``, "Anno 2070 in detail").
"""

from __future__ import annotations

from ..formats import bintree, savegame2070, savegame2070world
from ..infra.i18n import N_
from ..sources.assetdb import optional_int
from .container import SSaveFile
from .records import CSummary, SSection, STable, duration, guid_ref, utf16, wares_ref

SETUP = ("Seed", "RandomMap", "GameType", "WorldSize", "IslandSize", "Fertilities", "Resources", "StartCredit",
         "DifficultyPoints", "EnableTraderQuests", "DiscoveredMap", "StartWithWarehouse", "QuestFrequency")  # fmt: skip


def _text(node, path: str) -> str:
    found = node.path(path) if node is not None else None
    if found is None:
        return ""
    if found.text is not None:
        return found.text
    return utf16(found.data) if found.data else ""


def _load_list(summary: CSummary, stats, engine) -> None:
    section_node = summary.section(N_("common.save"))
    section_node.rows += [
        (N_("common.game"), "Anno 2070"),
        (N_("saves.game_version"), _text(stats, "GameStats/Version")),
        (N_("saves.play_time"), duration(optional_int(_text(stats, "GameStats/PlayingTimeMilliSec"), 0))),
        (N_("saves.money_load_list"), _text(stats, "GameStats/GoldAmount")),
        (N_("saves.population_load_list"), _text(stats, "GameStats/Inhabitants")),
        (N_("saves.save_kind"), _text(stats, "GameStats/SaveGameType")),
        (N_("saves.game_speed"), engine.value("m_GameSpeed", "") if engine is not None else ""),
    ]


def _profile(faction) -> object:
    """The player's profile GUID as a cell that can be named, "" for none."""
    guid = optional_int(faction.value("Profile"), 0)
    return guid_ref(guid) if guid else ""


def _resource(participant, name: str) -> int | None:
    node = participant.path(f"m_Resource/{name}")
    return (
        optional_int(node.text, 0) // savegame2070.CREDIT_UNIT if node is not None and node.text is not None else None
    )


def _participants(summary: CSummary, parameters, tree) -> None:
    credits, licences = {}, {}
    for participant in savegame2070.participants(tree):
        player_id = optional_int(participant.value("m_PlayerID"), -1)
        credits[player_id], licences[player_id] = _resource(participant, "Credits"), _resource(participant, "Licences")
    table = STable([N_("saves.player"), N_("ui.kind"), N_("common.name"), N_("mods.profile"), N_("common.difficulty"), N_("saves.team"), N_("common.colour"),
                   N_("saves.credits"), N_("saves.licences")])  # fmt: skip
    factions = parameters.find("FactionInfos") if parameters is not None else None
    for i in factions.children if factions is not None else []:
        participant_id = optional_int(i.value("PlayerId"), -1)
        color = optional_int(i.value("Color"), 0)
        table.rows.append([
            str(participant_id), _text(i, "Type/PlayerType"), _text(i, "Name"), _profile(i),
            _text(i, "Difficulty/Difficulty"), i.value("Team", ""), f"#{color & 0xFFFFFFFF:08X}",
            f"{credits[participant_id]:,}" if credits.get(participant_id) is not None else "",
            f"{licences[participant_id]:,}" if licences.get(participant_id) is not None else "",
        ])  # fmt: skip
    summary.m_sections.append(SSection(N_("saves.players"), table=table))


def _setup(summary: CSummary, parameters) -> None:
    section_node = summary.section(N_("mods.game_setup"))
    for name in SETUP:
        node = parameters.find(name) if parameters is not None else None
        if node is not None and node.text is not None:
            section_node.named.append((name, node.text))


def _population(island) -> list[int]:
    """Per player, the residents of every faction and level of the island."""
    out = [0] * savegame2070.PLAYER_SLOTS
    for _level, counts in savegame2070.resident_tables(island):
        for i, count in enumerate(counts or ()):
            out[i] += count
    return out


def _islands(summary: CSummary, world) -> None:
    table = STable(
        [
            N_("islands.island"),
            N_("common.name"),
            N_("common.file"),
            N_("saves.position"),
            N_("saves.size"),
            N_("saves.residents_per_player"),
        ]
    )
    islands = world.find("Islands") if world is not None else None
    children = islands.children if islands is not None else []
    for value in (child for child in children if child.name == "v"):
        cfg = value.find("IslandConfig")
        if cfg is None or not cfg.value("Filename"):
            continue  # the open sea
        residents = _population(value)
        people = ", ".join(f"{i}: {count:,}" for i, count in enumerate(residents) if count)
        table.rows.append([
            cfg.value("IslandID", ""), cfg.value("Name", ""), cfg.value("Filename", ""),
            f"{cfg.value('PositionX', '')}, {cfg.value('PositionZ', '')}", f"{cfg.value('Width', '')} x {cfg.value('Height', '')}",
            people or "-",
        ])  # fmt: skip
    section_node = SSection(N_("common.islands"), table=table)
    if world is not None:
        section_node.rows.append((N_("saves.world_size"), f"{world.value('Width', '')} x {world.value('Height', '')}"))
    summary.m_sections.append(section_node)


def _warehouses(summary: CSummary, view: savegame2070.SSave2070) -> None:
    """The stores with goods or items: where, whose, the capacity in tons, the goods and the items in stock."""
    table = STable(
        [
            N_("islands.island"),
            N_("saves.player"),
            N_("saves.capacity_tons"),
            N_("saves.goods_tracked"),
            N_("saves.items_in_stock"),
        ]
    )
    for house in savegame2070world.warehouses(view):
        if house.goods or house.items:
            items = guid_ref(*house.items) if house.items else ""
            table.rows.append([
                f"{house.island_name} ({house.island})", str(house.player), f"{house.capacity // savegame2070world.TON:,}",
                wares_ref(sorted(house.goods.items(), key=lambda pair: view.trees["save.sww"].tags.get(pair[0], 0))), items,
            ])  # fmt: skip
    summary.m_sections.append(SSection(N_("saves.warehouses"), table=table))


def _unlocks(summary: CSummary, view: savegame2070.SSave2070) -> None:
    """What each player's record lists: the items used and finished, the upgrades, the profile's effects."""
    table = STable(
        [
            N_("saves.player"),
            N_("saves.used_items"),
            N_("saves.finished_items"),
            N_("saves.upgrades"),
            N_("saves.profile_effects"),
        ]
    )
    for record in savegame2070.participants(view.trees["save.sww"]):
        player = optional_int(record.value("m_PlayerID"), -1)
        got = savegame2070world.unlocks(view, player)
        if any(got.values()):
            lists = [
                guid_ref(*got[key]) if got[key] else ""
                for key in ("used_items", "finished_items", "upgrades", "profile_effects")
            ]
            table.rows.append([str(player), *lists])  # fmt: skip
    summary.m_sections.append(SSection(N_("saves.unlocks_of_players"), table=table))


def summarize(save: SSaveFile) -> CSummary:
    summary = CSummary(save.game)
    stats_part, game_part, save_part = save.part("stats.xml"), save.part("game2.xml"), save.part("save.sww")
    stats = stats_part.tree() if stats_part else None
    game = game_part.tree() if game_part else None
    tree = save_part.tree() if save_part else None
    if not isinstance(tree, bintree.STree):
        summary.note(N_("saves.save_sww_no_binary_tag"))
        return summary
    engine = tree.path("SaveGame/m_GameEngine")
    _load_list(summary, stats, engine)
    parameters = (
        game.nodes[0] if isinstance(game, bintree.STree) and game.nodes else None
    )  # the game's setup comes first
    _participants(summary, parameters, tree)
    _setup(summary, parameters)
    _islands(summary, tree.path("SaveGame/WorldConfig"))
    view = savegame2070.SSave2070({}, {"save.sww": tree}, b"")  # the readers' view of the part that was read
    _warehouses(summary, view)
    _unlocks(summary, view)
    return summary
