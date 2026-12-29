"""What the UI editor shows in place of the canvas while no file is open (Qt): with no game open, one card with a
button for each game whose folder is set (else the way to the folder settings); with a game open, the files opened
last, the game's scenes as thumbnails and three lines on how the canvas is used.

``install(window)`` makes the page (``window.start_page``) in the window's centre; ``show(window)`` fills it for the
window's state and brings it to the front; ``thumbs_ready(window)`` hands it the Gallery's thumbnail maker.
docs/apps/ui-editor.md, "The window".
"""

from __future__ import annotations

from PySide6.QtWidgets import QLabel

from ..infra.i18n import N_, tr
from ..suite.widgets import emptystate
from ..suite.widgets.thumbgrid import CThumbGrid, STile
from ..uiengine import constructor, recipes
from . import itempath, recipemaker
from .uihost import APP, GAMES

TAG_TEXT = {
    recipes.READ: N_("ui.tag_read"),
    recipes.CARRIED: N_("ui.tag_carried"),
    recipes.INFERRED: N_("ui.tag_inferred"),
}
RECENT_SHOWN = 6  # how many of the files opened last the page offers [I]


class _CStartCard(emptystate.CCard):
    """The card fills itself anew when it is shown with no game open: only then is it in the Toolbox's window, which
    has the settings the "Set the game folders..." button opens."""

    def __init__(self, window) -> None:
        super().__init__()
        self.m_window = window

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self.m_window.game is None:
            show(self.m_window)


def install(window) -> None:
    window.start_page = _CStartCard(window)
    window.m_scene_grid = None  # the scenes' grid while the page shows a game
    window.centre.addWidget(window.start_page)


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
    found = emptystate.games_with_folder(window.settings, GAMES)
    card.set_text(tr("ui.start_title"), tr("ui.start_text") if found else tr("ui.start_no_folder"))
    for key in found:
        card.add_button(GAMES[key], lambda game=key: window.open_game(game))
    if not found and emptystate.can_set_folders(window):
        card.add_button(tr("ui.start_set_folders"), lambda: set_folders(window))


def set_folders(window) -> None:
    """Open the settings' Games and folders page (the window this page lives in has them), then offer the games
    again."""
    emptystate.set_folders(window, lambda: show(window) if window.game is None else None)


def _fill_files(window, card) -> None:
    files, game = window.game.m_files, window.game.m_key
    card.set_text(files_title(window), tr("ui.start_hint"))
    _fill_recipes(window, card)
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


def _fill_recipes(window, card) -> None:
    """The starts that make a new widget file: one button per recipe an extension registered, with what it makes and
    what its steps rest on as the tip."""
    found = constructor.starts(recipemaker.catalogue(window), False, True)
    if not found:
        return
    card.add_part(QLabel(tr("ui.start_recipes")))
    for start in found:
        if start.kind == constructor.ITEM:
            card.add_button(tr("ui.item_start"), lambda: itempath.start(window), tr("ui.item_start_tip"))
        else:
            tip = tr("ui.start_recipe_tip", what=start.what, tag=tr(TAG_TEXT[start.tag]))
            card.add_button(start.title, lambda key=start.key: recipemaker.make(window, key), tip)


def files_title(window) -> str:
    return tr("ui.start_game_title", game=GAMES.get(window.game.m_key, window.game.m_key))


def thumbs_ready(window) -> None:
    """The thumbnail maker of the open game is there (or the page was filled after it): the scenes' tiles in view
    are drawn by it, one after another, as the Gallery's are."""
    maker, grid = getattr(window, "m_thumbs", None), window.m_scene_grid
    if maker is not None and grid is not None:
        grid.m_load = lambda tile: maker.load(tile.key)
        grid.forget_pictures()
