"""The command palette's window (Qt): a search over the commands that can run now, the key shown beside each; the one
chosen runs. The rows are ``palette``'s; the list and its search are ``widgets.pick_from_list``. docs/tool-suite.md,
"The command palette".
"""

from __future__ import annotations

from collections.abc import Callable

from ...infra.i18n import tr
from ..widgets import widgets, windowkit
from . import commands, palette


def ask(
    window, registry: commands.CRegistry, app: str, state: dict, on_state: Callable[[], None] | None = None
) -> bool:
    """Ask which command to run (Ctrl+Shift+P): the rows hold every word typed; the one picked runs and is kept as
    used last in ``state`` (``on_state`` says it changed). False when cancelled or nothing could run."""
    recent = palette.recent_of(state)

    def found(query: str) -> list[tuple[str, object]]:
        return [(row.text, row.command_id) for row in palette.rows(registry, app, query, recent)]

    picked = widgets.pick_from_list(
        window,
        tr("central.cmd_command_palette"),
        "",
        found,
        size_px=windowkit.GO_TO_SIZE_PX,
        placeholder=tr("common.search_commands"),
    )
    if not isinstance(picked, str) or not palette.run(registry, picked, state):
        return False
    if on_state is not None:
        on_state()
    return True
