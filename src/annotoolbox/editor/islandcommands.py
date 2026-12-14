"""The ``island`` commands of the command line: ``island port`` makes islands of 117 or 1800 into islands of another
region or of the other game of their engine generation, and islands of an older game where an edition ports them
(``islandconvert``), all into one mod; ``island regions`` lists a game's regions.

``register(sub)`` adds them (the Toolbox's ``island`` group and ``anno-toolbox island``); the port is imported
when a command runs, so the parser needs nothing beyond the standard library. docs/commands.md "island".
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from ..infra.i18n import tr
from ..islands.ports import regions


def env_var(key: str) -> str:
    """The environment variable naming a game's install (``ANNO117_DIR``, ``ANNO2070_DIR``)."""
    return f"ANNO{key.removeprefix('anno').upper()}_DIR"


def register(sub: argparse._SubParsersAction) -> None:
    port_parser = sub.add_parser("port", help="port islands to another region of their game, or to another game")
    port_parser.add_argument(
        "game", help="the game the islands are of: anno117, anno1800, or an older game this edition ports"
    )
    port_parser.add_argument("islands", nargs="+", help="island files (game paths: .a7m, an older game's .isd)")
    port_parser.add_argument(
        "--to", required=True, help="the target region, <game>:<region> (island regions lists them)"
    )
    port_parser.add_argument(
        "--out", type=Path, required=True, help="the mods folder; the mod goes into <out>/<mod id>"
    )
    port_parser.add_argument("--mod-id", default="island-port", help="the mod's id and folder name")
    port_parser.add_argument("--name", default="", help="the new island's name (one island only)")
    port_parser.add_argument(
        "--pool-region", default="", help="the pool region it is registered in (default the target's)"
    )
    port_parser.add_argument(
        "--fit",
        choices=["map"],
        default="",
        help="map: no pool asset, the island takes its donor's fixed places on the game's maps (a size the pool lacks)",
    )
    port_parser.add_argument(
        "--reskin",
        action="store_true",
        help="keep rocks and other ground models only the source has, drawn with the target region's ground textures",
    )
    port_parser.add_argument(
        "--src", type=Path, help="the source game's install (default ANNO117_DIR, ANNO1800_DIR, ...)"
    )
    port_parser.add_argument("--dst", type=Path, help="the target game's install, for a port to the other game")
    port_parser.add_argument("--cache", type=Path, help="where the install index and the regions' inventories are kept")
    port_parser.set_defaults(func=cmd_convert)
    regions_parser = sub.add_parser("regions", help="the regions of a game and what their islands name")
    regions_parser.add_argument("game", choices=list(regions.generation()))
    regions_parser.set_defaults(func=cmd_regions)


def open_game(key: str, folder: Path | None, cache: Path | None):
    """An install as an ``islandconvert.CGameSide`` (the folder, else its environment variable)."""
    from ..othergames.installs import GAMES
    from .islandconvert import CGameSide

    var = env_var(key)
    root = folder or (Path(os.environ[var]) if os.environ.get(var) else None)
    if root is None or not root.is_dir():
        raise ValueError(tr("islands.no_install_pass_set", game=key, var=var))
    tree = GAMES[key].index(root, cache / "index" if cache else None)
    if key == "anno117":
        from ..islands.islandview import CFiles

        tree = CFiles(tree)
    return CGameSide(key, tree, cache, root)


def cmd_convert(args) -> int:
    from ..modloader.modswap import check_folder_name, check_holds
    from . import islandconvert

    mod_id = check_folder_name(args.mod_id)  # one folder name: never "..", a path or a device name
    check_holds(args.out.resolve() / mod_id, mod_id)  # before the port's work: never another mod's or a game's folder
    games = islandconvert.source_games()
    if args.game not in games:
        raise ValueError(tr("islands.no_port_edition_ports", game=args.game, games=", ".join(games)))
    if not any(region.id == args.to for region in regions.every_region()):
        raise ValueError(tr("islands.unknown_region_island_regions_lists", region=args.to))
    if args.name and len(args.islands) > 1:
        raise ValueError(tr("islands.name_names_one_island_given", count=len(args.islands)))
    target = regions.region(args.to)
    source_game = open_game(args.game, args.src, args.cache)
    target_game = source_game if target.game == args.game else open_game(target.game, args.dst, args.cache)
    requests = [
        islandconvert.SRequest(
            args.game,
            path.replace("\\", "/").lower(),
            args.to,
            args.name,
            args.pool_region,
            args.fit,
            should_reskin=args.reskin,
        )
        for path in dict.fromkeys(args.islands)
    ]
    done = islandconvert.convert_all(source_game, target_game, requests, log=print)
    for item in done:
        print(islandconvert.summary(item))
    out = args.out.resolve() / mod_id
    written = islandconvert.write_mod(out, mod_id, mod_id, target.game, done)
    print(tr("islands.count_islands_written_out", count=len(written), out=out))
    return 0


def cmd_regions(args) -> int:
    for region in regions.regions(args.game):
        pool = region.island_region + (f"/{region.sub_region}" if region.sub_region else "")
        print(
            f"{region.id}\t{tr(region.label)}\t{pool}\t{region.material_set or '(default set)'}\t{region.ambient}\t{region.vegetation}"
        )
    return 0
