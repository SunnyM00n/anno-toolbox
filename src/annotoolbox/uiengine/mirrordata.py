"""The game mirror's logic without Qt: which open scenes show a file, the widget files a scene places, where a point of
the mirror falls on a layer's picture, and what a push to the running game said.

The window (``uiedit.mirror``) keeps the widgets and calls these. What is open and what is asked next is ``follow``;
the values are ``liverecord``'s. docs/apps/ui-editor.md, "The game mirror".
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from ..infra.i18n import tr
from ..modloader.mods import GAME_NUMBER, read_mod
from . import elements


def templates(root: dict) -> list[str]:
    """The widget files a scene's own elements place, in the file's order."""
    return [
        element.template for element in elements.tree(root).walk() if element.kind == "container" and element.template
    ]


def mod_id(folder, game: str) -> str:
    """The id of the mod installed in ``folder`` for ``game``; "" when it holds none."""
    found, _ = read_mod(folder, GAME_NUMBER.get(game))
    return found.m_mod_id if found is not None else ""


def showing(files, stack: Iterable, parts: Mapping[str, Sequence], key: str) -> list[str]:
    """The open states whose scenes show the file ``key``: the scene itself, a file it places, or deeper. ``stack`` is
    the open scenes in the game's order (each with ``state`` and ``scene``), ``parts`` the files each state placed."""
    entry = files.m_entries.get(key)
    placed = set(files.scene_states([entry.path])) if entry is not None and not entry.is_scene else set()
    return [
        scene.state
        for scene in stack
        if scene.scene == key or scene.state in placed or any(part.file == key for part in parts.get(scene.state, []))
    ]


def pixel_at(
    x: float, y: float, scale: float, size: tuple[int, int], window: tuple[int, int]
) -> tuple[int, int] | None:
    """The pixel of a layer picture (``size`` in pixels) under the widget's point (x, y), for a mirror drawn at
    ``scale`` over a game window of ``window``; None outside the picture."""
    pixel_x, pixel_y = int(x / scale * size[0] / window[0]), int(y / scale * size[1] / window[1])
    return (pixel_x, pixel_y) if 0 <= pixel_x < size[0] and 0 <= pixel_y < size[1] else None


def push_message(reply, states: Sequence[str]) -> tuple[str, bool]:
    """What a push said, for the status bar: the text, and whether the game took it. ``reply`` is None where no mod
    of the project is installed, an exception, or the link's answer."""
    if reply is None:
        return tr("ui.mirror_push_install_first"), False
    if isinstance(reply, Exception):
        return tr("ui.mirror_push_failed", why=reply), False
    if not reply.is_ok:
        return tr("ui.mirror_push_refused", why=reply.message or reply.status), False
    return tr("ui.mirror_pushed", states=", ".join(states)), True
