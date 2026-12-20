"""The suite's settings: the game folders (detected from the Ubisoft and Steam installs and the drives), the
workspace, the theme, the interface language, the window layouts, kept in one file in ``%LOCALAPPDATA%`` that every app reads.

``CSettings`` is the record (``load`` fills an unset game folder from ``detect``, once a day), ``appdata`` the folder; the island
editor's ``editorapp.CApp`` and the asset editor take it from here. Plan: ``docs/tool-suite.md`` (C3).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

from ..infra import i18n, keptplace
from ..infra.buildcache import write_atomic
from ..infra.i18n import N_, tr
from ..othergames import installs, linuxfinder
from ..paths import config_dir, local_data_dir
from ..sources import gametree

THEMES = ("system", "light", "dark")
SETTINGS_FILE = "editor-app.json"  # every app's settings, in ``settings_file()``


def appdata() -> Path:
    return local_data_dir()


def usable_workspace(value: str | Path) -> Path:
    """The workspace named by ``value``, else ``appdata()/workspace`` for an empty one (it would be the current folder).
    A relative value stays as it is, so every reader agrees on one folder; ``CSettings.problems`` reports it."""
    named = str(value or "").strip()
    return Path(named) if named else appdata() / "workspace"


def settings_file() -> Path:
    """The settings file of every app (the config folder: the data folder on Windows, ``~/.config`` on Linux)."""
    return config_dir() / SETTINGS_FILE


def registry_installs() -> list[Path]:
    """Install folders the Ubisoft launcher and Steam know of (Windows only)."""
    found: list[Path] = []
    try:
        import winreg
    except ImportError:
        return found
    for root, key in (
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Ubisoft\Launcher\Installs"),
    ):
        try:
            with winreg.OpenKey(root, key) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sub:
                            found.append(Path(winreg.QueryValueEx(sub, "InstallDir")[0]))
                    except OSError:
                        continue
        except OSError:
            continue
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            steam = Path(winreg.QueryValueEx(k, "SteamPath")[0])
        library = steam / "steamapps" / "libraryfolders.vdf"
        roots = [steam]
        if library.is_file():
            roots += [
                Path(library_path.replace("\\\\", "\\"))
                for library_path in re.findall(r'"path"\s+"([^"]+)"', library.read_text("utf-8", "ignore"))
            ]
        for library_root in roots:
            found += anno_folders(library_root / "steamapps" / "common")
    except OSError:
        pass
    return found


def anno_folders(parent: Path) -> list[Path]:
    """The entries of ``parent`` named like an Anno game; none for a folder that is not there or cannot be listed
    (a drive without a disc, a folder of another user)."""
    try:
        return [child for child in parent.iterdir() if child.name.lower().startswith("anno")]
    except OSError:
        return []


def candidates() -> list[Path]:
    if linuxfinder.applies():
        return linuxfinder.candidates(linuxfinder.machine())
    out = registry_installs()
    for drive in "CDEFGH":
        for parent in (
            "Ubisoft",
            "Games",
            "Program Files (x86)/Ubisoft/Ubisoft Game Launcher/games",
            "Program Files/Ubisoft",
        ):
            out += anno_folders(Path(f"{drive}:/") / parent)
    return out


def detect() -> dict[str, str]:
    """The game folders this machine has, as far as they can be found (off Windows: Steam, Proton and the Wine
    launchers, ``linuxfinder``; ``mods`` is then empty until 117 has made its folder in its prefix)."""
    if linuxfinder.applies():
        return linuxfinder.detect()
    return {"mods": str(gametree.user_dir("anno117") / "mods"), **installs.detect(candidates())}


def found_text(folder: str) -> str:
    """Where the finder took a settings folder from, for the setup page and the folders dialog ("" on Windows, and for a
    folder typed by hand)."""
    if not linuxfinder.applies() or (hit := linuxfinder.origin_of(folder)) is None:
        return ""
    found, user = hit
    launcher = linuxfinder.LAUNCHERS[found.kind]
    if user:
        return tr("common.user_folder_from_prefix", launcher=launcher, where=found.where)
    if found.via == "library":
        return tr("common.found_in_library", launcher=launcher, where=found.where)
    return tr("common.found_in_prefix", launcher=launcher, where=found.where)


def is_2070(folder: Path) -> bool:
    return installs.GAMES["anno2070"].is_install(folder)


def installed(game: str, given: str = "") -> tuple[CSettings, Path | None]:
    """The suite's settings and ``game``'s install folder for a command: ``given`` (its ``--folder``), else the
    settings'; None for a folder that is not there."""
    settings = CSettings.load(settings_file())
    folder = given or getattr(settings, game, "")
    return settings, Path(folder) if folder and Path(folder).is_dir() else None


VIEW_SWITCHES_VERSION = 1  # 1: "View in its own window" is on by default (2026-12-16); older files are migrated once


def _read(path: Path) -> dict:
    """The settings file's record ({} when there is none); one that does not read is renamed to
    ``<name>.unreadable-<time>`` (kept for the person to look at) and {} returned."""
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):  # ValueError: not JSON, or not UTF-8
        pass
    try:
        os.replace(path, path.with_name(f"{path.name}.unreadable-{datetime.now():%Y%m%d-%H%M%S}"))
    except OSError:
        pass  # left where it is: the next save writes over it
    return {}


@dataclass
class CSettings:
    anno117: str = ""
    anno2070: str = ""
    mods: str = ""
    anno1404: str = ""  # the other games (installs.GAMES), each optional
    anno1701: str = ""
    anno1800: str = ""
    anno2205: str = ""
    game: str = ""  # the game every app of the suite is on (``suite.gamesync``); empty: none picked yet
    mods1800: str = ""  # 1800's mods folder (Documents/Anno 1800/mods): "Build & install" copies there, set by hand
    patch2205: str = ""  # the 2205 install folder "Build & install" writes into (its maindata/file.db): set by hand
    # higher-resolution textures the viewers read in place of 2070's (docs/texture-intake.md); empty: off
    texture_intake: str = ""
    look: str = "toolbox"  # toolbox | windows11 (``theme.looks``); one this system lacks is kept and drawn as toolbox
    backdrop: bool = True  # the Windows 11 look's window backdrop, where the system has it (``suite.glass``)
    theme: str = "system"  # system | light | dark (``theme``)
    language: str = "en"  # the interface language, a language of ``i18n.languages()``; read at the start of an app
    interface_size: int = 100  # the interface's text size in percent of the system's (``theme.apply_size``)
    renderer: str = ""  # the 3D views' device (``render.rhiview.BACKENDS``); empty: the default
    rendering: dict = field(default_factory=dict)  # per game: its look, backend and frame switches (render.nativelook)
    # per game (render.quality.GAMES): a preset or a Custom record; none: 117 follows the player's engine.ini
    quality: dict = field(default_factory=dict)
    view_switches: dict = field(default_factory=dict)  # the island editor's Performance switches turned off or on
    # the version of the switches' defaults this file was last saved under (``VIEW_SWITCHES_VERSION``)
    view_switches_version: int = 0
    hardware: bool = True  # hardware acceleration; off: a software adapter from the next start (render.nativelook)
    native_shaders: bool = True  # 117's game look binds the game's shipped shaders; off: the earlier way (nativegpu)
    check_updates: bool = True  # look for a newer release at the start, once a day (``suite.updates``)
    last_update_check: str = ""  # the ISO date of the last check that got an answer
    helper_seen: str = ""  # SHA256 of the link helper the last checked release carried (``updates.helper_check``)
    last_game_scan: str = ""  # the ISO date of the last look for the games on this machine (``find_games``)
    setup_done: bool = False  # the first-run setup page was answered (``suite.setupchoices``)
    shortcut_start_menu: bool = True  # the Start menu entry the setup page keeps (``suite.shortcuts``)
    shortcut_desktop: bool = True  # the desktop shortcut the setup page keeps
    cache_cap_gb: int = 10  # the most the kept pictures and the island editor's models may take (``infra.keptclean``)
    workspace: str = field(default_factory=lambda: str(appdata() / "workspace"))
    project: str = ""  # the open project's folder (``suite.project``); empty: the workspace is the project
    own_reserve: list = field(default_factory=list)  # the user's own GUID reserve (``suite.guidranges``), made once
    known_projects: list = field(
        default_factory=list
    )  # the project folders opened or saved, to keep their GUID ranges apart
    brush_falloff: str = "smooth"  # the island editor's start values for a new island (``editor.desktop.desktopgroup``)
    snap_places: str = "off"  # ``snapping.MODES``
    snap_turns: str = "off"  # ``snapping.TURNS``
    snap_onto_ground: bool = False
    layout: dict = field(default_factory=dict)  # the window's geometry and dock state, base64 (workbench)
    apps: dict = field(default_factory=dict)  # per app of the suite: its own remembered state (``shell``)

    @classmethod
    def load(cls, path: Path, today: date | None = None) -> CSettings:
        """The settings in ``path``; a file that does not read (cut short, not JSON) is set aside beside it and the
        defaults are used, so the apps still start. ``today``: a test's date for the daily look for the games."""
        settings = cls()
        for key, value in _read(Path(path)).items():
            # a value of another kind (a file edited by hand: "apps": null) would stop an app much later
            if key in cls.__dataclass_fields__ and type(value) is type(getattr(settings, key)):
                setattr(settings, key, value)
        if not settings.workspace.strip():  # a relative one stays: ``problems`` says it, the setup page shows it
            settings.workspace = str(usable_workspace(""))
        settings.migrate_view_switches()
        settings.find_games(today or date.today())
        settings.language = i18n.use(
            settings.language
        )  # every app loads its settings first: that is where the language is chosen
        return settings

    def migrate_view_switches(self) -> None:
        """Once per file: the first start under ``VIEW_SWITCHES_VERSION`` 1 turns "View in its own window" on (it became
        the default on 2026-12-16, but the Settings window stored every switch, so a file saved before holds the old
        default as a choice). Later choices are kept: the version is saved with them."""
        if self.view_switches_version >= VIEW_SWITCHES_VERSION:
            return
        if self.view_switches.get("own_window") is False:
            self.view_switches = {**self.view_switches, "own_window": True}
        self.view_switches_version = VIEW_SWITCHES_VERSION

    def find_games(self, today: date | None = None) -> None:
        """Fill the unset game folders from ``detect``. Few people have every game, and the look over the registry
        and the drives waits on a drive that sleeps or has no disc: with ``today`` it is made once a day at most
        (every start asks), without it now (the setup page, asked for by the person)."""
        if all(getattr(self, k) for k in ("mods", *installs.GAMES)):
            return
        if today is not None and self.last_game_scan == today.isoformat():
            return
        if today is None:
            linuxfinder.forget()  # asked for by the person: look again
        for k, value in detect().items():
            if not getattr(self, k) and value:
                setattr(self, k, value)
        self.last_game_scan = (today or date.today()).isoformat()

    def index_dir(self, key: str) -> Path:
        """Where the apps keep the index of one installed game's archives (one for every app of the suite): the
        install's folder in the cache root (``infra/keptplace``), so the workspace holds the user's data only. A game
        without a folder has no install to key by: its index folder stays the workspace's."""
        folder = getattr(self, key, "")
        return keptplace.install_folder_of(key, folder) if folder else self.old_index_dir(key)

    def old_index_dir(self, key: str) -> Path:
        """Where the index of a game's archives lay before 2026-12-14 (the workspace's ``game-index``): the
        migration moves it (``keptmigrate``) and the user's own ``ui/field-names.json`` is read from it still."""
        return usable_workspace(self.workspace) / "game-index" / key

    def save(self, path: Path) -> None:
        """Whole or not at all: a crash while saving keeps the file as it was."""
        write_atomic(Path(path), json.dumps(asdict(self), indent=1).encode("utf-8"))

    def problems(self, games: tuple[str, ...] | None = None) -> list[str]:
        """What is missing for the games in use (``games``: their keys, None for 117 and 2070 with the others)."""
        out = [
            message for key in (("anno117", "anno2070") if games is None else games) if (message := self.missing(key))
        ]
        out += _not_absolute(N_("common.workspace"), self.workspace)
        return out + (self.mods_problems() if games is None else [])

    def missing(self, key: str) -> str:
        """Why the game ``key``'s folder is not its install; "" when it is."""
        game = installs.GAMES[key]
        folder = getattr(self, key).strip()
        if folder and game.is_install(Path(folder)):  # an empty setting is no folder (it would be the current one)
            return ""
        looking = tr("common.and").join([game.exes[0], *game.needs])
        return tr("common.not_found_looking_folder", game=game.name, files=looking)

    def mods_problems(self) -> list[str]:
        """What keeps an install into 117's mods folder from running (its Documents folder may not be there yet)."""
        out = _not_absolute(N_("common.mods_folder"), self.mods)
        if not out and not Path(self.mods).parent.is_dir():
            out.append(tr("common.mods_folders_parent_not_exist"))
        return out


def _not_absolute(label: str, value: str) -> list[str]:
    if value.strip() and Path(value).is_absolute():
        return []
    return [tr("common.must_set_absolute_path_written", folder=tr(label))]
