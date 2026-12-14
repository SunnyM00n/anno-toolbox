"""The ``mod import`` command: import a mod into a new project, optionally build it back and compare the build with
the mod (docs/mod-import.md). ``add_import(sub)`` adds it to a ``mod`` command group's parser; ``register(sub)`` adds
the whole ``mod`` group (the Toolbox's). Needs no window.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from ..infra.i18n import tr
from ..modloader.mods import MODINFO_NAMES
from . import (
    archivemod,
    archivemodbuild,
    buildparts,
    carriedpart,
    importchecks,
    importmeta,
    importresume,
    projectimport,
    reimport,
)
from . import project as projects
from .settings import CSettings, settings_file


def register(sub: argparse._SubParsersAction) -> argparse._SubParsersAction:
    """The ``mod`` group with ``import``; returns the group's subparsers for the commands the apps add to it."""
    group = sub.add_parser("mod", help="mods: import a whole mod into a project (docs/mod-import.md)")
    commands = group.add_subparsers(dest="mod_command", required=True)
    add_import(commands)
    add_resume(commands)
    add_reimport(commands)
    return commands


def add_import(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "import",
        help="import a mod (a folder or a .zip, or an older game's archive) into a new project folder; the mod is never changed",
    )
    parser.add_argument(
        "source", type=Path, help="the mod folder (the one with modinfo.json), a .zip, or an older game's .rda archive"
    )
    parser.add_argument(
        "--game",
        default=None,
        help="an older game's archive mod: the game it is for (anno2070, anno1404, anno1701, anno2205); a folder of "
        "loose files by game path needs it, an archive only when its version leaves two games (V2.0: 1404, 2070)",
    )
    parser.add_argument("folder", type=Path, help="the new, empty folder of the project")
    parser.add_argument(
        "--copy", action="store_true", help="copy every file (default: hard links where the disk allows)"
    )
    parser.add_argument(
        "--no-hash",
        action="store_true",
        help="do not read every file for its SHA-256 (much faster for a very large mod)",
    )
    parser.add_argument("--build", action="store_true", help="then build the mod into <folder>/build/<mod id>")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="then build, and compare the build with the source (exit 1 if not identical)",
    )
    parser.add_argument(
        "--settings", type=Path, default=None, help="the Toolbox's settings file (the own GUID reserve)"
    )
    parser.set_defaults(func=cmd_import)


def _say(text: str) -> None:
    if text:
        print(text, file=sys.stderr, flush=True)


def cmd_import(args: argparse.Namespace) -> int:
    path = args.settings or settings_file()
    settings = CSettings.load(path)
    if getattr(args, "game", None) or (args.source.is_file() and args.source.suffix.lower() == ".rda"):
        return _import_archive(args, settings, path)
    report = projectimport.import_mod(
        args.source,
        args.folder,
        settings,
        _say,
        should_use_links=not args.copy,
        is_hashed=not args.no_hash,
        context=importchecks.context_from_settings(settings, path.parent / importresume.PENDING),
    )
    settings.save(path)
    print("\n".join(report.lines()))
    print(tr("common.import_took", seconds=f"{report.seconds:.1f}"))
    if not (args.build or args.verify):
        return 0
    proj = projects.CProject.open(args.folder)
    started = time.monotonic()
    left_out: list[str] = []
    try:
        parts = buildparts.build_parts(proj, left_out)
    except buildparts.CMissingExtra as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    result = projects.build(proj, parts, settings, _say, notes=left_out)
    print("\n".join(result.lines()))
    print(tr("common.import_built_in", seconds=f"{time.monotonic() - started:.1f}"))
    if not args.verify:
        return 0
    started = time.monotonic()
    source, ignore = _source_folder(args.source, proj)
    diff = carriedpart.compare_trees(source, proj.build_dir, _say, ignore)
    print("\n".join(diff.lines()))
    print(tr("common.import_compared_in", seconds=f"{time.monotonic() - started:.1f}"))
    return 0 if diff.identical else 1


def _import_archive(args: argparse.Namespace, settings: CSettings, path: Path) -> int:
    """``mod import`` for an older game's archive mod (docs/mod-import.md, section 16): import, and with ``--build`` /
    ``--verify`` build the archive again and compare its members (and its bytes) with the source."""
    try:
        report = archivemod.import_archive_mod(
            args.source, args.folder, args.game, settings, _say, should_use_links=not args.copy
        )
    except projectimport.CImportRefused as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    settings.save(path)
    print("\n".join(report.lines()))
    print(tr("common.import_took", seconds=f"{report.seconds:.1f}"))
    if not (args.build or args.verify):
        return 0
    proj = projects.CProject.open(args.folder)
    left_out: list[str] = []
    try:
        parts = buildparts.build_parts(proj, left_out)
    except buildparts.CMissingExtra as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    result = projects.build(proj, parts, settings, _say, buildparts.deliveries(), left_out)
    print("\n".join(result.lines()))
    if not args.verify:
        return 0
    built = proj.build_dir / report.archive
    diff = archivemodbuild.compare_members(args.source, built, _say)
    print("\n".join(diff.lines()))
    if args.source.is_file():
        same = archivemodbuild.same_bytes(args.source, built)
        if same:
            print(tr("common.archive_mod_bytes_same"))
        else:
            print(tr("common.archive_mod_bytes_differ"))
    return 0 if diff.identical else 1


def _source_folder(source: Path, proj: projects.CProject) -> tuple[Path, tuple[str, ...]]:
    """What to compare the build with: the mod itself, or for a ``.zip`` (no folder) the files the import kept, the
    ``modinfo`` the build adds then left out of the comparison."""
    if source.is_file():
        return carriedpart.carried_root(proj), MODINFO_NAMES
    return source, ()


def add_resume(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "resume", help="finish an import that was cut short (the project folder holds import-state.json), or remove it"
    )
    parser.add_argument("folder", type=Path, nargs="?", help="the half-made project's folder (not needed with --list)")
    parser.add_argument(
        "--discard", action="store_true", help="remove the half-made project instead (the mod is not touched)"
    )
    parser.add_argument("--list", action="store_true", help="list the half-made imports the Toolbox knows of and stop")
    parser.add_argument("--settings", type=Path, default=None, help="the Toolbox's settings file")
    parser.set_defaults(func=cmd_resume)


def cmd_resume(args: argparse.Namespace) -> int:
    path = args.settings or settings_file()
    registry = path.parent / importresume.PENDING
    if args.list:
        print(
            "\n".join(pending_import.line() for pending_import in importresume.pending(registry))
            or tr("common.import_pending_none")
        )
        return 0
    if args.folder is None:
        print(f"error: {tr('common.import_folder_needed')}", file=sys.stderr)
        return 2
    if args.discard:
        gone = importresume.discard(args.folder, registry)
        print(tr("common.import_discarded" if gone else "common.import_resume_none", folder=args.folder))
        return 0 if gone else 1
    settings = CSettings.load(path)
    try:
        report = importresume.resume(
            args.folder, settings, _say, importchecks.context_from_settings(settings, registry), is_resumable=False
        )
    except projectimport.CImportRefused as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    settings.save(path)
    print("\n".join(report.lines()))
    return 0


def add_reimport(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser(
        "reimport",
        help="compare a mod with its project by the import's manifest and take what changed (never overwrites an edit unasked)",
    )
    parser.add_argument("project", type=Path, help="the imported project's folder")
    parser.add_argument(
        "source", type=Path, nargs="?", default=None, help="the mod (default: the one the project came from)"
    )
    parser.add_argument("--apply", action="store_true", help="carry it out (without: only the comparison is printed)")
    parser.add_argument(
        "--conflicts",
        choices=(reimport.KEEP, reimport.TAKE),
        default=reimport.KEEP,
        help="for a file both sides changed: keep the project's (default) or take the mod's",
    )
    parser.set_defaults(func=cmd_reimport)


def cmd_reimport(args: argparse.Namespace) -> int:
    meta = importmeta.read_meta(args.project)
    source = args.source or Path(meta.source if meta else "")
    try:
        made = reimport.plan(args.project, source, _say)
    except projectimport.CImportRefused as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("\n".join(made.lines()))
    if not args.apply:
        made.dispose()
        return 0
    print("\n".join(reimport.apply(made, reimport.choose_all(made, args.conflicts), _say)))
    return 0
