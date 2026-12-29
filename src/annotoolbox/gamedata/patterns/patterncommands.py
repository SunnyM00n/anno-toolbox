"""The ``patterns`` command group: list, rewrite or check one game's asset patterns (docs/reference/asset-patterns.md).

``patterns <game> show`` lists the stored kinds and systems and needs no install; ``update`` rewrites the stored files from
an install and ``check`` prints what drifted against it (exit 1 on drift). ``register(sub)`` adds the group to the
Toolbox's parser. Each game has its own stored files and its own install; the games are never read together.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from ...paths import REPO_ROOT
from . import patterndata
from .game117 import pattern117, patternkind117, patternsystem117
from .game1800 import pattern1800, patternkind1800, patternsystem1800
from .game2070 import pattern2070, patternkind2070, patternsystem2070
from .game2205 import pattern2205, patternkind2205, patternsystem2205

GAMES = ("117", "2070", "1800", "2205")
ENV = {"117": "ANNO117_DIR", "2070": "ANNO2070_DIR", "1800": "ANNO1800_DIR", "2205": "ANNO2205_DIR"}
KINDS = {"117": patternkind117, "2070": patternkind2070, "1800": patternkind1800, "2205": patternkind2205}
SYSTEMS = {"117": patternsystem117, "2070": patternsystem2070, "1800": patternsystem1800, "2205": patternsystem2205}


def register(sub: argparse._SubParsersAction) -> None:
    group = sub.add_parser("patterns", help="the asset patterns of one game: list them, rewrite them, check them")
    games = group.add_subparsers(dest="patterns_game", required=True, metavar="{" + ",".join(GAMES) + "}")
    for game in GAMES:
        one = games.add_parser(game, help=f"the asset patterns of Anno {game}")
        commands = one.add_subparsers(dest="patterns_command", required=True, metavar="{show,update,check}")
        for name, text in (
            ("show", "the stored kinds and systems"),
            ("update", "rewrite the stored files from the install"),
            ("check", "print what drifted against the install"),
        ):
            command = commands.add_parser(name, help=text)
            if name != "show":
                command.add_argument("--src", default=os.environ.get(ENV[game]), help=f"the install (or {ENV[game]})")
            command.add_argument("--kind", help="one kind or area only (the systems are left alone)")
            command.add_argument("--system", help="one system or area only (the kinds are left alone)")
            command.set_defaults(func=run, game=game, action=name)


def run(args: argparse.Namespace) -> int:
    try:
        if args.action == "show":
            return show(args.game, args.kind, args.system)
        if not args.src:
            raise patterndata.CPatternError(f"--src (or {ENV[args.game]}) is required")
        lines = work(args.game, Path(args.src), args.action == "update", args.kind, args.system)
    except patterndata.CPatternError as error:
        print(f"error: {error}")
        return 1
    if args.action == "check" and not lines:
        print("the stored patterns match the install")
    if lines:
        print("\n".join(lines))
    return 1 if lines and args.action == "check" else 0


def selection(game: str, kind: str | None, system: str | None) -> tuple[list, list]:
    """The kinds and the systems a command works on: both, or only those a flag names (a name or an area)."""
    kinds, systems = KINDS[game].discover(), SYSTEMS[game].discover()
    if kind is None and system is None:
        return kinds, systems
    return pick(kinds, kind, "kind") if kind is not None else [], pick(systems, system, "system") if system else []


def pick(items: list, only: str, what: str) -> list:
    picked = [item for item in items if only in (item.name, item.area)]
    if not picked:
        raise patterndata.CPatternError(f"no {what} or area {only!r}")
    return picked


def show(game: str, kind: str | None, system: str | None) -> int:
    kinds, systems = selection(game, kind, system)
    stored = patterndata.kinds_dir(game), patterndata.systems_dir(game)
    for label, items, folder in (("kind", kinds, stored[0]), ("system", systems, stored[1])):
        for item in items:
            path = folder / f"{item.name}.json"
            data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
            detail = "no stored file"
            if data:
                detail = f"{data['assets']} assets" if label == "kind" else f"{len(data['features'])} feature groups"
            print(f"{label:6} {item.area:18} {item.name:32} {detail}")
    return 0


def work(game: str, src: Path, is_update: bool, kind: str | None, system: str | None) -> list[str]:
    """The lines ``update`` or ``check`` of ``game`` print; ``check`` is clean when there are none."""
    kinds, systems = selection(game, kind, system)
    if game == "117":
        return work117(src, is_update, kinds, systems)
    module = {"2070": pattern2070, "1800": pattern1800, "2205": pattern2205}[game]
    sheet, wide = load(game, module, src)
    action = "update" if is_update else "check"
    lines = getattr(KINDS[game], action)(sheet, kinds) if kinds else []
    lines += getattr(SYSTEMS[game], action)(wide, systems) if systems else []
    return lines


def load(game: str, module, src: Path):
    """The game's sheet of assets and the sheet the systems read (2070's has the configuration read in too)."""
    from ...othergames.installs import GAMES as INSTALLS

    if game == "2070":
        from ...sources.overlay import CSourceTree

        tree = CSourceTree(str(src))
        sheet = module.load(tree, tree.m_archives[-1].name if tree.m_archives else "unknown")
        return sheet, patternsystem2070.with_config(sheet, tree)
    tree = INSTALLS[f"anno{game}"].tree(src)
    sheet = module.load(tree, module.install_build(src, tree))
    return sheet, (pattern2205.with_extras(sheet, tree) if game == "2205" else sheet)


def lua_text() -> str:
    """The Lua class list the systems' ``lua`` expressions run over; empty when the checkout's copy is not there."""
    path = REPO_ROOT / "docs" / "toolbox" / "formats" / "lua-api.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def work117(src: Path, is_update: bool, kinds: list, systems: list) -> list[str]:
    from ...sources.anno117 import CAnno117Assets

    assets = CAnno117Assets(str(src))
    patches = sorted(assets.maindata.glob("zz_patchfiles_*.rda"))
    context = patternkind117.SContext(
        assets, pattern117.build_index(assets.m_text), patches[-1].name if patches else "unknown"
    )
    lines: list[str] = []
    collected = patternkind117.collect(context, kinds) if kinds else {}
    for item in kinds:
        fresh = patternkind117.build(context, item, collected[item.name])
        path = pattern117.pattern_path(item.name)
        if is_update:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(pattern117.render_pattern(fresh), encoding="utf-8", newline="\n")
            lines.append(f"pattern {item.name}: {fresh['assets']} assets")
            continue
        stored = pattern117.read_pattern(item.name)
        report = patternkind117.drift(stored, fresh) if stored else None
        if report is None or not report.is_clean:
            lines.append(f"pattern {item.name}: " + ("no file (run update)" if report is None else "drifted"))
    data = patternsystem117.collect(context, systems) if systems else {}
    for system in systems:
        fresh = patternsystem117.build(system, data[system.name], context.game_build, lua_text())
        path = patternsystem117.system_path(system.name)
        if is_update:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(patternsystem117.render(fresh), encoding="utf-8", newline="\n")
            lines.append(f"system {system.name}: {len(fresh['features'])} feature groups")
            continue
        stored = patternsystem117.read(system.name)
        if stored is None or not patternsystem117.drift(stored, fresh).is_clean:
            lines.append(f"system {system.name}: " + ("no file (run update)" if stored is None else "drifted"))
    return lines
