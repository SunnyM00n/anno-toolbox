"""What the UI editor shows in place of the canvas while no file is open (Qt): with no game open, one card with a
button for each game whose folder is set (else the way to the folder settings); with a game open, the files opened
last, the game's scenes as thumbnails and three lines on how the canvas is used.

``install(window)`` makes the page (``window.start_page``) in the window's centre; ``show(window)`` fills it for the
window's state and brings it to the front; ``thumbs_ready(window)`` hands it the Gallery's thumbnail maker.
docs/apps/ui-editor.md, "The window".
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QLabel

from ..infra.i18n import tr
from ..suite import emptystate
from ..suite.thumbgrid import CThumbGrid, STile
from .uihost import APP, GAMES

RECENT_SHOWN = 6  # how many of the files opened last the page offers [I]


def install(window) -> None:
    window.start_page = emptystate.CCard()
    window.m_scene_grid = None  # the scenes' grid while the page shows a game
    window.centre.addWidget(window.start_page)


def games_with_folder(settings, games: dict[str, str]) -> list[str]:
    """The games (keys of ``games``) whose install folder is set in the settings and is there."""
    return [key for key in games if getattr(settings, key, "") and Path(getattr(settings, key)).is_dir()]


def show(window) -> None:
    """Fill the page for the window as it is (no game, or a game and no file) and show it in place of the canvas."""
    card = window.start_page
    card.clear()
    window.m_scene_grid = None
    if window.game is None:
        _fill_games(window, card)
    else:
        _fill_files(window, card)
    window.centre.setCurrentWidget(card)


def _fill_games(window, card) -> None:
    found = games_with_folder(window.settings, GAMES)
    card.set_text(tr("ui.start_title"), tr("ui.start_text") if found else tr("ui.start_no_folder"))
    for key in found:
        card.add_button(GAMES[key], lambda game=key: window.open_game(game))
    if not found:
        card.add_button(tr("ui.start_set_folders"), lambda: set_folders(window))


def set_folders(window) -> None:
    """Open the Toolbox's settings (the window this page lives in has them), then offer the games again."""
    edit = getattr(window.window(), "edit_settings", None)
    if edit is None:
        window.statusBar().showMessage(tr("ui.start_no_settings"))
        return
    edit()
    if window.game is None:
        show(window)


def _fill_files(window, card) -> None:
    files, game = window.game.m_files, window.game.m_key
    card.set_text(files_title(window), tr("ui.start_hint"))
    kept = window.settings.apps.get(APP, {}).get("recent_files", {})
    recent = [key for key in (kept.get(game) or []) if key in files.m_entries][:RECENT_SHOWN]
    if recent:
        card.add_part(QLabel(tr("ui.start_recent")))
    for key in recent:
        card.add_button(files.title(key), lambda chosen=key: window.open_file(chosen), files.m_entries[key].path)
    found = (entry.key for entry in files.of_kind("SC"))
    scenes = sorted(found, key=lambda key: (files.title(key).lower(), key))
    if not scenes:
        return
    card.add_part(QLabel(tr("ui.start_scenes", n=len(scenes))))
    grid = card.add_part(CThumbGrid())
    grid.setMinimumHeight(2 * grid.gridSize().height() + 8)
    grid.setDragEnabled(False)
    grid.m_is_waiting = window.m_is_layout_synchronous
    grid.chosen.connect(window.open_file)
    grid.set_tiles([STile(key, files.title(key), files.m_entries[key].path, key) for key in scenes])
    window.m_scene_grid = grid
    thumbs_ready(window)


def files_title(window) -> str:
    return tr("ui.start_game_title", game=GAMES.get(window.game.m_key, window.game.m_key))


def thumbs_ready(window) -> None:
    """The thumbnail maker of the open game is there (or the page was filled after it): the scenes' tiles in view
    are drawn by it, one after another, as the Gallery's are."""
    maker, grid = getattr(window, "m_thumbs", None), window.m_scene_grid
    if maker is not None and grid is not None:
        grid.m_load = lambda tile: maker.load(tile.key)
        grid.forget_pictures()
