"""Anno 1800 to the Toolbox, one way: the game's "open in the editor" command starts a batch file in its ``Tools/ToolOne``
folder with the selected object's GUID; the file this module writes there leaves the GUID in a request file, and
``CWatcher`` (a thread of the Toolbox's window) turns it into the same ``edit.request`` event Anno 117's link sends, so
the asset editor opens that asset. No helper library and no pipe: 1800 has none. Nothing here changes the game on its own:
``install`` is asked for (a game folder without spaces; never over a ``launch.bat`` that is not ours), ``uninstall``
removes only ours; the Toolbox never offers the game's data reload for 1800. docs/guides/live-link.md, "Anno 1800".
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from ...infra.buildcache import write_atomic
from ...infra.i18n import tr
from ..settings import appdata
from . import livelink

GAME = "anno1800"
TOOL_FOLDER = ("Tools", "ToolOne")
BAT_NAME = "launch.bat"
MARK = "rem anno-toolbox live link hand-over"
FOLDER = "live-link"
POLL = 1.0  # seconds between looks at the request file


class CUnsuitableFolder(OSError):
    """The game's folder cannot take the hand-over."""


def folder_ok(game_dir: Path) -> bool:
    """The game starts the batch file by an unquoted command line: a space anywhere in its path breaks it."""
    return " " not in str(bat_path(game_dir))


def request_file(data: Path | None = None) -> Path:
    """Where the batch file leaves the GUID (``data``: the Toolbox's application-data folder, for a test)."""
    return (data or appdata()) / FOLDER / f"edit-request-{GAME}.json"


def bat_text(request: Path) -> str:
    """The batch file: the game calls it as ``launch.bat -startGUID <guid>``; it writes the request as JSON, prints
    nothing (the game's child holds both ends of a pipe nobody reads) and returns at once."""
    folder, file = batch_path(request.parent), batch_path(request)
    return (
        f"@echo off\r\n{MARK}\r\n"
        f'if not exist "{folder}" mkdir "{folder}" >nul 2>&1\r\n'
        f'>"{file}" echo {{"game":"{GAME}","guid":%2}}\r\n'
        "exit /b 0\r\n"
    )


def batch_path(path: Path) -> str:
    """``path`` as the ASCII batch file names it: a user folder with other letters (a user named ``Jörg``) through the
    variable that holds it, which cmd expands itself; ``CUnsuitableFolder`` when no variable covers it."""
    text = str(path)
    if text.isascii() and "%" not in text:
        return text
    for var in ("LOCALAPPDATA", "APPDATA", "USERPROFILE"):
        base = os.environ.get(var)
        if base and Path(path).is_relative_to(base):
            rest = "\\".join(Path(path).relative_to(base).parts)  # cmd's separator on any host the file is written on
            if rest.isascii() and "%" not in rest:
                return f"%{var}%\\{rest}" if rest else f"%{var}%"
    raise CUnsuitableFolder(tr("common.letters_games_start_file_cannot", path=path))


def bat_path(game_dir: Path) -> Path:
    return Path(game_dir).joinpath(*TOOL_FOLDER, BAT_NAME)


def install(game_dir: Path, data: Path | None = None) -> Path:
    """Write the batch file into the game's ``Tools/ToolOne``; ``FileExistsError`` when another ``launch.bat`` is there
    (the game's own tool start is never replaced), ``CUnsuitableFolder`` when the folder's path has a space."""
    path = bat_path(game_dir)
    if not folder_ok(game_dir):
        raise CUnsuitableFolder(
            tr(
                "common.space_name_game_starts_file",
                path=path,
            )
        )
    if path.is_file() and MARK not in path.read_text(encoding="utf-8", errors="replace"):
        raise FileExistsError(tr("common.not_suites_left", path=path))
    text = bat_text(request_file(data))
    write_atomic(path, text.encode("ascii"))  # CRLF as written, for cmd.exe; whole, the game's helper reads it
    return path


def uninstall(game_dir: Path) -> bool:
    """Remove the Toolbox's batch file; False when there is none or it is not ours."""
    path = bat_path(game_dir)
    if not path.is_file() or MARK not in path.read_text(encoding="utf-8", errors="replace"):
        return False
    path.unlink()
    return True


def take_request(data: Path | None = None) -> dict | None:
    """The request the game left (read and removed), or None; only a number as the GUID is taken."""
    path = request_file(data)
    try:
        text = path.read_text(encoding="utf-8")
        path.unlink()
        found = json.loads(text)
    except (OSError, ValueError):
        return None
    guid = found.get("guid") if isinstance(found, dict) else None
    if not isinstance(guid, int) or isinstance(guid, bool) or guid <= 0:
        return None
    return {"game": GAME, "guid": guid}


class CWatcher:
    """Looks for the request file every ``POLL`` seconds and emits ``edit.request`` on the Toolbox's current link."""

    def __init__(self, data: Path | None = None, interval_s: float = POLL) -> None:
        self._m_data, self._m_interval_s = data, interval_s
        self._m_stop = threading.Event()
        self._m_thread = threading.Thread(target=self._run, name="live-link-handover", daemon=True)

    def start(self) -> CWatcher:
        self._m_thread.start()
        return self

    def stop(self) -> None:
        self._m_stop.set()

    def _run(self) -> None:
        while not self._m_stop.wait(self._m_interval_s):
            request = take_request(self._m_data)
            if request:
                livelink.current().emit(livelink.EDIT_REQUEST, request)
