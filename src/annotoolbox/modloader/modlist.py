"""One game's mods as a list, Qt-free and announcing nothing: ``CModList`` for one game's mods folder.

It scans the folders the loader searches, reads the profiles, builds the load order and its problems and reads the last
start's log. What changes a mod or a profile and tells the running game belongs to the mod manager app
(``modmgr.manager.CModManager`` builds on this class); the Mod diff reads through this one.
``docs/apps/mod-manager.md``.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ..infra.i18n import tr
from ..sources import gametree
from . import catalog, checks, loadlog
from .mods import GAME_NUMBER, loader_roots
from .profilefile import CProfileText
from .profiles import CProfileError, CProfileStore

GAMES = {key: gametree.GAMES[key] for key in ("anno117", "anno1800")}  # the games with a mod manager: title


class CModList:
    """One game's mods: ``mods_dir`` is the Documents ``mods`` folder (profiles, ``profile.txt``, the log live there),
    ``game_dir`` the install (its ``mods`` folders are searched too), ``public_dir`` where mod.io keeps its mods."""

    def __init__(
        self,
        game: str,
        mods_dir: Path,
        game_dir: Path | None = None,
        public_dir: Path | None = None,
        cache: Path | None = None,
    ) -> None:
        if game not in GAMES:
            raise ValueError(f"no mod manager for {game}: one of {', '.join(GAMES)}")
        self.m_game, self.m_mods_dir = game, Path(mods_dir)
        self.m_game_dir = Path(game_dir) if game_dir else None
        self.m_cache = cache
        self.m_roots = loader_roots(game, self.m_game_dir, self.m_mods_dir, public_dir)
        self.m_anno = GAME_NUMBER.get(game)
        self.m_store = CProfileStore(self.m_mods_dir)
        self.m_catalog = catalog.SCatalog(self.m_roots)
        self.m_stamp: tuple | None = None  # the folders' change times at the last scan

    @property
    def name(self) -> str:
        return GAMES[self.m_game]

    # the mods

    def scan(self) -> catalog.SCatalog:
        self.m_stamp = self._stamp()
        self.m_catalog = catalog.scan(self.m_roots, self.m_anno)
        return self.m_catalog

    def _stamp(self) -> tuple:
        """The change times of the mods folders: an install or a removal changes the folder that holds the mod."""
        stamp = []
        for root in self.m_roots:
            try:
                stamp.append(root.path.stat().st_mtime_ns)
            except OSError:
                stamp.append(None)
        return tuple(stamp)

    def rescan_if_changed(self) -> bool:
        """Scan again when a mods folder changed since the last scan (a stat per folder, no listing); True if it did."""
        if self.m_stamp == self._stamp():
            return False
        self.scan()
        return True

    # the profiles

    def profile_names(self) -> list[str]:
        return self.m_store.names()

    def active(self) -> str:
        return self.m_store.active()

    def read(self, name: str) -> CProfileText | None:
        """A profile's text; None for the empty name (no profile: no mods) or a profile whose file is missing."""
        if not name or not self.m_store.exists(name):
            return None
        return self.m_store.read(name)

    def create_profile(self, name: str, from_name: str = "", should_enable_new: bool = False) -> Path:
        """A new profile: a copy of ``from_name``, else an empty one (nothing listed; ``should_enable_new`` for
        ``EnableNewMods``)."""
        if from_name:
            return self.m_store.copy(from_name, name)
        return self.m_store.create(name, should_enable_new=should_enable_new)

    # the order and what is wrong

    def plan(self, name: str) -> checks.SPlan:
        return checks.plan_profile(self.m_catalog, self.read(name), name)

    def deep_check(self, name: str, progress: Callable[[str], None] | None = None) -> list[checks.SIssue]:
        """The slow checks (``checks.deep_check``) with the game's files when the install is known."""
        say = progress or (lambda _t: None)
        plan = self.plan(name)
        tree = None
        if self.m_game_dir is not None and self.m_game_dir.is_dir():
            say(tr("mods.opening_game_files", game=self.name))
            try:
                tree = gametree.open_game(self.m_game, self.m_game_dir, self.m_cache)
            except (OSError, ValueError, KeyError) as error:
                say(tr("mods.game_files_not_opened_patches_not_applied", error=error))
        read_base = None if tree is None else (lambda path: tree.read(path) if tree.exists(path) else None)
        has_base = None if tree is None else tree.exists
        return checks.deep_check(
            plan, self.m_mods_dir, read_base, has_base, progress, should_lint=self.m_anno is not None
        )

    # the last start

    def log(self) -> loadlog.SLoadLog | None:
        return loadlog.read_log(self.m_mods_dir)


MODS_FIELD = {"anno117": "mods", "anno1800": "mods1800"}  # the setting of each game's Documents ``mods`` folder


def folders_for_settings(settings, game: str) -> tuple[Path, Path | None, Path | None]:
    """The mods folder (the Documents folder's standard place when the setting is empty), the install and a cache
    inside the workspace, of ``game`` for the Toolbox's settings (``suite.settings.CSettings``)."""
    mods = str(getattr(settings, MODS_FIELD[game], "") or "").strip() or str(gametree.user_dir(game) / "mods")
    installed = str(getattr(settings, game, "") or "").strip()
    workspace = str(getattr(settings, "workspace", "") or "").strip()
    cache = Path(workspace) / "mods-cache" / game if workspace else None
    return Path(mods), Path(installed) if installed else None, cache


def for_settings(settings, game: str) -> CModList:
    """The mod list of ``game`` for the Toolbox's settings."""
    mods, installed, cache = folders_for_settings(settings, game)
    return CModList(game, mods, installed, catalog.public_folder(), cache)


__all__ = ["GAMES", "CModList", "CProfileError", "folders_for_settings", "for_settings"]
