"""The mod manager's logic behind one object, with no window: ``CModManager`` for one game's mods folder.

``modloader.modlist.CModList`` scans the folders the loader searches, reads the profiles, builds the load order and its
problems and reads the last start's log; this adds what changes a mod or a profile: it installs and removes mods, tells
the running game (the live link) and knows whether the game runs. The window (``window.CModManagerWindow``) only shows
what this returns and calls what this does; tests use it on a synthetic mods folder.
``docs/apps/mod-manager.md``.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ..infra.i18n import tr
from ..modloader import catalog, install, modlist
from ..modloader.modlist import GAMES, CModList
from ..modloader.profiles import CProfileError
from ..suite.link import linkannounce, livelink
from . import gameguard


class CModManager(CModList):
    """One game's mods and what changes them: the parameters are ``CModList``'s, with ``lister`` (the running
    processes, a seam for tests) and ``trash`` (where a removed mod goes)."""

    def __init__(
        self,
        game: str,
        mods_dir: Path,
        game_dir: Path | None = None,
        public_dir: Path | None = None,
        cache: Path | None = None,
        lister: Callable[[], set[str]] | None = None,
        trash: install.Trash = install.recycle,
    ) -> None:
        super().__init__(game, mods_dir, game_dir, public_dir, cache)
        self.m_lister, self.m_trash = lister, trash
        self.m_notice = ""  # the live link's sentence for the last removal
        self.m_deferred: tuple | None = None  # (background, say): announce off the window's thread, say it later

    # the mods

    def _announce(self, call: Callable[[], linkannounce.SNotice]) -> str:
        """The sentence of ``call`` (an announcement); with a window attached (``deferred``) it is said by the window
        when the game has answered, and "" comes back."""
        if self.m_deferred is None:
            return call().text
        background, say = self.m_deferred
        linkannounce.announce_in_background(background, say, call)
        return ""

    def install(
        self,
        source: Path,
        progress: Callable[[str], None] | None = None,
        placed: list[install.SInstalled] | None = None,
    ) -> list[install.SInstalled]:
        """A mod folder, a folder of mods or a zip into the mods folder (the Documents one). ``progress`` is told
        each step and may raise to stop; ``placed`` then holds the mods that are in (the game is told of them)."""
        found = [] if placed is None else placed
        try:
            install.install_path(source, self.m_mods_dir, self.m_anno, self.m_trash, progress, found)
        finally:
            for one in found:  # one announcement per mod; the whole folder counts as changed
                one.notice = linkannounce.announce_install(one.mod_id, one.folder, {}).text
        return found

    def remove(self, card: catalog.SModCard, should_announce: bool = True) -> str:
        """The mod folder of ``card`` to the recycle bin; the profiles keep its line (the game notes it as not installed).
        A window that moves the folder off its thread passes ``should_announce=False`` and calls ``announce_removal`` on its own."""
        if card.mod is not None and card.mod.m_parent is not None:
            raise install.CInstallError(tr("mods.nested_mod_part_mods_folder"))
        where = install.remove_mod(card.folder, [root.path for root in self.m_roots], self.m_trash)
        if should_announce:
            self.announce_removal(card)
        return where

    def announce_removal(self, card: catalog.SModCard) -> None:
        """Tell the running game that the mod of ``card`` is gone (``notice`` holds the sentence unless it is said later)."""
        self.m_notice = self._announce(lambda: linkannounce.announce((livelink.ASSETS, livelink.TEXTS), card.mod_id))

    # the profiles

    def set_mod(self, name: str, mod_id: str, is_on: bool) -> str:
        """Switch a mod on or off in a profile (its line changed, or added). Returns the live link's sentence for the
        status line: what the running game needs for it (nothing changed: "")."""
        text = self.m_store.read(name)
        if not text.set_state(mod_id, is_on):
            return ""
        self.m_store.save(name, text)
        return self._announce(lambda: linkannounce.announce((livelink.ASSETS, livelink.TEXTS), mod_id))

    def set_enable_new(self, name: str, is_on: bool) -> str:
        text = self.m_store.read(name)
        if not text.set_enable_new(is_on):
            return ""
        self.m_store.save(name, text)
        return self._announce(lambda: linkannounce.announce((livelink.ASSETS, livelink.TEXTS)))

    # the game

    def game_state(self) -> gameguard.SGameState:
        return gameguard.state(self.m_game, self.m_lister)

    def warning(self, editing: str) -> str:
        """What to say before a profile change while the game runs."""
        return gameguard.change_warning(self.game_state(), editing, self.active())


def for_settings(settings, game: str, **kwargs) -> CModManager:
    """The manager of ``game`` for the Toolbox's settings (``suite.settings.CSettings``): the install, the mods folder
    (the Documents folder's standard place when the setting is empty) and a cache inside the workspace."""
    mods, installed, cache = modlist.folders_for_settings(settings, game)
    return CModManager(game, mods, installed, catalog.public_folder(), cache, **kwargs)


__all__ = ["GAMES", "CModManager", "CProfileError", "for_settings"]
