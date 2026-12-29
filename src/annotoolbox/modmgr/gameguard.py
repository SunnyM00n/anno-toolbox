"""Whether the game is running, and what a profile change means then.

The loader reads the profile when the game starts and again at a hot reload; a hot reload (Shift+F3 with the hot
reload mod) takes the **active** profile and the game rewrites that file, so a change made to another profile does
nothing there and a change to the active one can be written over. ``state`` finds the game by its process (and the
live link), ``change_warning`` says it, ``reload_in_game`` asks the running game to reload through the Toolbox's live
link (``suite.link.livelink``). ``docs/apps/mod-manager.md`` "The game is running"; ``docs/engine-modloader.md`` "Reloading while
the game runs". Stdlib only besides the link.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..infra import processes
from ..infra.i18n import tr
from ..sources.gametree import EXES, GAMES
from ..suite.link import livelink


@dataclass(frozen=True)
class SGameState:
    game: str
    is_running: bool  # a process of the game is there
    is_linked: bool  # the live link has a game connected

    @property
    def name(self) -> str:
        return GAMES.get(self.game, self.game)

    @property
    def busy(self) -> bool:
        return self.is_running or self.is_linked


def system_lister() -> set[str]:
    """The running processes by the system's own list (a ``tasklist`` call of about half a second). Tests replace this
    seam (``tests/conftest.py``) so none of them runs it; the window calls it off its thread."""
    return processes.process_names()


def state(game: str, lister: Callable[[], set[str]] | None = None) -> SGameState:
    lister = lister or system_lister
    exe = EXES.get(game, "").rsplit("/", 1)[-1].lower()
    link = livelink.current().status()
    names_it = not link.game or GAMES.get(game, game).lower() in link.game.lower()  # a link to another game: no
    return SGameState(game, bool(exe) and exe in lister(), link.is_connected and names_it)


def change_warning(now: SGameState, editing: str, active: str) -> str:
    """The sentence to show before a profile change while the game runs ("" when it does not)."""
    if not now.busy:
        return ""
    text = tr("mods.running_profile_change_takes_effect", game=now.name)
    text += " " + tr(
        "mods.hot_reload_shift_plus_f3",
        active=active or tr("common.none"),
    )
    if editing and editing != active:
        text += " " + tr("mods.you_editing_not_active_one", name=editing)
    return text


def reload_in_game(mod: str = "") -> livelink.SReply:
    """Ask the running game to reload the assets and texts of its mods (the loader's hot reload). Without a link the
    reply says what to do by hand."""
    return livelink.current().reload(livelink.ASSETS, mod=mod, mode="full")


def reload_text(reply: livelink.SReply, active: str) -> str:
    """What to tell the person about a reload's reply, the active-profile trap included."""
    trap = " " + tr("mods.reloads_active_profile_not_one", active=active or tr("common.none"))
    if reply.is_ok:
        return tr("mods.reload_asked_message", message=reply.message or reply.status) + trap
    return f"{reply.message or reply.status}.{trap}"
