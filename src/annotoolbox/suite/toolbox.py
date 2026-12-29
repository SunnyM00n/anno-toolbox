"""The Toolbox's one entry point: the commands that need no window (``suite.cli``), and the window.

Anything but a window-less command starts the Toolbox's window (on the Islands app when an island is named); that needs
the ``gui`` extra, and without it ``main`` says so instead of failing in an import. ``main`` is the entry point of the
installed command and of ``python -m <package>``. docs/tool-suite.md.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..infra.i18n import tr
from .apps.extspecs import SIslandStart
from .cli import GROUPS, group_parser, gui_missing, report_errors, run_group, start_log, window_parser


def run_window(argv: list[str]) -> int:
    args = window_parser().parse_args(argv)
    if message := gui_missing():
        print(message, file=sys.stderr)
        return 2
    if getattr(sys, "frozen", False) or sys.stderr is None:  # the installed program, or no console to print to
        report_errors(show=(lambda _text, _log: None) if args.smoke else None)  # a smoke start never waits on a box
        start_log()
    from .shell import splash

    updated = ""
    if not args.smoke:
        from .update import installevents

        # before the heavy imports below: the person sees the program start at once
        updated = installevents.take_updated()
        splash.show(updated)
    try:
        if updated:  # only a start after an update (never a smoke start) looks further
            from .update import updaterun

            # an update over several releases may be one step short: go on before any main window opens
            if updaterun.continue_after_update(updated):
                return 0
        return start_window(args)
    finally:
        splash.close()  # it closes itself when the first window shows; this is the error and early-exit way


def default_app(args: argparse.Namespace, is_frozen: bool) -> str:
    """The app the Toolbox's window opens on: ``--app``'s, else the island editor's page when an island file or its
    options are given (``island_start``) or for the installed program (its shortcut), else the Models app."""
    if args.app:
        from .apps import apps

        return apps.forwarded(args.app)
    return "islands" if is_frozen or island_start(args) else "models"


def island_start(args: argparse.Namespace) -> SIslandStart | None:
    """What the island arguments ask of the Islands app; None when none is given."""
    if not (args.island or args.mod or args.edits or args.games):
        return None
    return SIslandStart(args.island, args.mod, args.edits, args.games)


def start_window(args: argparse.Namespace) -> int:
    from .shell import splash

    splash.status(tr("common.loading_apps"))
    from .apps import apps
    from .shell import shell

    return shell.run(
        apps.available(),
        start=default_app(args, bool(getattr(sys, "frozen", False))),
        parts=apps.parts(),
        deliveries=apps.deliveries(),
        has_smoke=args.smoke,
        island_start=island_start(args),
    )


def console_program(executable: str | None = None, is_frozen: bool | None = None) -> bool:
    """Whether this is the installed console program: started bare it prints its help, the window program (and a
    source checkout's command) opens the window. On Windows the installed program is two files of one name,
    ``AnnoToolbox.exe`` (the window) and ``AnnoToolbox.com`` (the console build), told apart by the suffix; on Linux
    there is one program, which opens the window."""
    is_frozen = bool(getattr(sys, "frozen", False)) if is_frozen is None else is_frozen
    return is_frozen and Path(executable or sys.executable).suffix.lower() == ".com"


def main(argv: list[str] | None = None) -> int:
    from .update import installevents

    installevents.run()  # the installer's start-up calls first: before Qt and the arguments (it exits for one of them)
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] and argv[0] in GROUPS:
        return run_group(argv)
    if argv[:1] in (["-h"], ["--help"]) or (not argv and console_program()):
        print(group_parser().format_help())
        print(window_parser().format_help())
        return 0
    return run_window(argv)


if __name__ == "__main__":
    sys.exit(main())
