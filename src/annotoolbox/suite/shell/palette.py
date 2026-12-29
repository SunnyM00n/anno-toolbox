"""The command palette's rows (no Qt): every command of the registry that a person can run now, found by the words
typed, with its key shown, the ones used last first; and the Game console's commands as registry entries.

``rows(registry, app, query, recent)`` is what the palette window lists, ``remember(state, command_id)`` keeps a
command used in the settings, ``console_commands(game, run)`` enters the game's console commands into the registry.
The window is ``palettewindow``. docs/tool-suite.md, "The command palette".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ...infra.i18n import tr
from ..link.console import debugcommands as dc
from . import commands, gotorows

RECENT_LIMIT = 8  # commands remembered as used last
RECENT_KEY = "recent"  # in the palette's state of the settings
KEY_GAP = "    "  # between a command's name and its key
CONSOLE_PREFIX = "console."  # the ids of the console commands in the registry
CONSOLE_OPEN = "console.open"


@dataclass(frozen=True)
class SRow:
    """One line of the palette: what it shows and the command it runs."""

    text: str
    command_id: str


def row_text(command: commands.SCommand) -> str:
    """The command's name, then its first key when it has one."""
    return f"{command.text()}{KEY_GAP}{command.keys[0]}" if command.keys else command.text()


def rows(
    registry: commands.CRegistry, app: str, query: str, recent: tuple[str, ...] = (), limit: int = gotorows.ROW_LIMIT
) -> list[SRow]:
    """The commands of ``app`` (and the global ones) that can run now and hold every word of ``query``; those used
    last stand first (as ``recent`` lists them), the rest by name. A command with no way to run is not listed."""
    usable = [c for c in registry.for_palette(app) if c.run is not None and c.is_enabled()]
    usable.sort(key=lambda c: recent.index(c.id) if c.id in recent else len(recent))  # stable: names within a group
    found = gotorows.by_words(((row_text(c), c.id) for c in usable), query, limit)
    return [SRow(text, str(command_id)) for text, command_id in found]


def run(registry: commands.CRegistry, command_id: str, state: dict) -> bool:
    """Run ``command_id`` if it is there, can run now and has something to run; it is remembered as used last. False
    (nothing run, nothing remembered) otherwise."""
    if command_id not in registry:
        return False
    command = registry.get(command_id)
    if command.run is None or not command.is_enabled():
        return False
    remember(state, command_id)
    command.run()
    return True


def recent_of(state: dict) -> tuple[str, ...]:
    kept = state.get(RECENT_KEY)
    return tuple(str(item) for item in kept) if isinstance(kept, list) else ()


def remember(state: dict, command_id: str) -> None:
    """Keep ``command_id`` as the one used last, at most ``RECENT_LIMIT`` of them."""
    state[RECENT_KEY] = [command_id, *(c for c in recent_of(state) if c != command_id)][:RECENT_LIMIT]


def console_commands(game: str, run) -> list[commands.SCommand]:
    """The Game console's commands of ``game`` as registry entries (palette only, no menu, no key); ``run(command_id)``
    opens the console on one. Their names start with the console's, so the palette groups them."""
    console = tr("central.debug_commands")
    return [
        commands.SCommand(
            CONSOLE_PREFIX + re.sub(r"[^a-z0-9_.\-]", "-", command.id.lower()),  # an extension's id may be any text
            scope=commands.GLOBAL,
            literal=f"{console}: {tr(command.title)}",
            run=lambda found=command.id: run(found),
        )
        for command in dc.commands(game).values()
    ]
