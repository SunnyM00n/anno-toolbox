"""The ``viewer-files`` command: every model config of an installed game looked up as the viewer looks its files up.

``register(sub)`` adds it to a parser (the Toolbox's command line); the check is ``filecheck``'s,
with ``--islands`` the island editor's drawing of a sample of the game's islands too (docs/apps/viewer.md).
"""

from __future__ import annotations

import argparse
import sys

GAMES = ("anno117", "anno1800", "anno2205", "anno2070", "anno1404", "anno1701")


def register(sub: argparse._SubParsersAction) -> None:
    files_parser = sub.add_parser(
        "viewer-files",
        help="every model config of an installed game looked up as the viewer and the island editor look its files "
        "up: meshes, textures of every slot, nested configs, effects, animations; what finds no file, by reason, and "
        "the textures that do not decode (docs/apps/viewer.md 'How files are found')",
    )
    files_parser.add_argument("game", choices=GAMES)
    files_parser.add_argument(
        "--folder", default="", help="the install (default: the folder in the Toolbox's settings)"
    )
    files_parser.add_argument(
        "--sample", type=int, default=0, help="files check this many configs, picked evenly (default: all)"
    )
    files_parser.add_argument("--no-decode", action="store_true", help="skip the decode check of the textures found")
    files_parser.add_argument("--examples", type=int, default=4, help="names listed per kind and reason")
    files_parser.add_argument(
        "--islands",
        type=int,
        default=0,
        help="also open this many of the game's islands in the island "
        "editor and draw what they place its way (their configs are checked by the viewer's rules too)",
    )
    files_parser.set_defaults(func=cmd_viewer_files)


def cmd_viewer_files(args: argparse.Namespace) -> int:
    from ..modelkit import filecheck
    from ..sources import gametree
    from ..suite.apps import appbus
    from ..suite.settings import installed

    settings, folder = installed(args.game, args.folder)
    if folder is None:
        print(f"viewer-files: no install folder for {args.game} (--folder, or set it in the Toolbox)", file=sys.stderr)
        return 2
    placed, island_lines = (), []
    if args.islands:  # the island editor answers through the core (service island.check_files)
        answer = appbus.query("island.check_files", {"game": args.game, "folder": str(folder), "count": args.islands})
        placed, island_lines = tuple(answer["configs"]), answer["lines"]
    tree = gametree.open_game(args.game, folder, settings.index_dir(args.game))
    options = filecheck.SCheckOptions(args.sample, not args.no_decode, args.examples, placed)
    report = filecheck.check(tree, options, lambda k, total: print(f"  {k} of {total} configs", file=sys.stderr))
    print("\n".join(report.lines() + island_lines))
    return 0
