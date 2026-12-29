"""A game's folder that is not set or not found, told as an InfoBar with the action that fixes it (docs/ux-design.md,
"Notifications"): every app calls ``report`` where its open path meets the problem, so the wording is in one place.

``problem(settings, key)`` says what is wrong ("unset", "missing" or ""); ``report(window, settings, key, retry)`` posts
the InfoBar to the Toolbox window the app sits in (the status bar when the app runs without one); its "Set folder…"
opens the Settings window on Games and folders and, once the folder is there, takes the bar away and calls ``retry``.
``report_error`` does the same for a ``CGameFolderError`` that came back from a background job.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ...infra.i18n import tr
from ...sources import gametree
from . import notify

UNSET, MISSING = "unset", "missing"
GAMES_PAGE = "games"  # the key of the Settings window's Games and folders page (``shell.settingsdialog.GAMES``)
NOTE_PREFIX = "game-folder:"


def problem(settings, key: str) -> str:
    """``UNSET`` when no folder is named for game ``key``, ``MISSING`` when the named one isn't a folder, else ""."""
    named = str(getattr(settings, key, "") or "").strip()  # an empty name is no folder: Path("") is the current one
    if not named:
        return UNSET
    return "" if Path(named).is_dir() else MISSING


def note_key(key: str) -> str:
    return NOTE_PREFIX + key


def toolbox_of(widget):
    """The Toolbox window that holds ``widget`` (the one with the notices and the Settings window), None when there
    is none (an app run on its own, a test)."""
    found = widget
    while found is not None:
        if hasattr(found, "m_notices") and hasattr(found, "edit_settings"):
            return found
        found = found.parentWidget()
    return None


def _text_for(settings, key: str, why: str) -> str:
    game = gametree.GAMES.get(key, key)
    if why == MISSING:
        return tr("gamefolder.not_found", game=game, folder=str(getattr(settings, key, "")))
    return tr("gamefolder.not_set", game=game)


def report(window, settings, key: str, retry: Callable[[], None] | None = None, why: str = "") -> bool:
    """Tell the person that game ``key``'s folder is not set or not found, with "Set folder…". ``why``: the finding
    of ``problem`` when the caller has it. False when the folder is fine (nothing is posted). ``retry`` runs after
    the folder was set."""
    why = why or problem(settings, key)
    if not why:
        return False
    text = _text_for(settings, key, why)
    toolbox = toolbox_of(window)
    if toolbox is None:
        bar = window.statusBar() if hasattr(window, "statusBar") else None
        if bar is not None:
            bar.showMessage(text)
        return True
    toolbox.m_notices.post(
        notify.SNote(
            note_key(key),
            "warning",
            text,
            action=tr("gamefolder.set"),
            on_action=lambda: _set_folder(toolbox, settings, key, retry),
        )
    )
    return True


def report_error(window, settings, error: object, retry: Callable[[], None] | None = None) -> bool:
    """``report`` for what a background job returned: True when ``error`` is a ``CGameFolderError`` (told as an
    InfoBar), False for any other result."""
    if not isinstance(error, gametree.CGameFolderError):
        return False
    return report(window, settings, error.m_game, retry) or _post_plain(window, str(error))


def _post_plain(window, text: str) -> bool:
    """The folder is fine now (set meanwhile): the error's own text, in the status bar."""
    if hasattr(window, "statusBar"):
        window.statusBar().showMessage(text)
    return True


def _set_folder(toolbox, settings, key: str, retry: Callable[[], None] | None) -> None:
    """The action: the Settings window on Games and folders; when the game's folder is there, the bar goes and
    ``retry`` runs."""
    toolbox.edit_settings(GAMES_PAGE)
    if problem(settings, key):
        return
    toolbox.m_notices.dismiss(note_key(key))
    if retry is not None:
        retry()
