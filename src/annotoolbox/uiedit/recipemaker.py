"""Making a widget file from a recipe in the UI editor's window (Qt): the recipes the extensions register, the questions
asked, the new file added to the project and the file rules run over it.

``catalogue(window)`` is what the start page offers; ``make(window, name)`` asks for the file's name and the recipe's
parameters, makes the file (``uiengine.constructor``), saves it into the project, opens it and tells the person what the
registered rules found. docs/apps/ui-editor.md, "Recipes".
"""

from __future__ import annotations

from PySide6.QtWidgets import QInputDialog, QMessageBox

from ..infra.i18n import tr
from ..suite.apps import features
from ..suite.widgets import dialogs
from ..uiengine import basicrecipes, constructor, recipes
from . import buildnote

TITLE = "ui.dialog_title"


def catalogue(window) -> dict[str, recipes.SRecipe]:
    """The recipes registered for the window's UI source, by name."""
    found: dict[str, recipes.SRecipe] = dict(basicrecipes.catalogue())
    for spec in features.extensions(features.UI_RECIPES).values():
        if window.m_source.key in spec.kinds:
            found.update(spec.catalogue())
    return found


def rules() -> list:
    """The registered rules over a new file, as ``run(files, data)`` functions."""
    return [spec.run for spec in features.extensions(features.UI_SAVE_RULES).values()]


def ask_params(window, recipe: recipes.SRecipe) -> dict[str, str] | None:
    """The recipe's parameters, asked one by one; None when the person cancels."""
    given: dict[str, str] = {}
    for param in recipe.params:
        value, is_ok = QInputDialog.getText(window, tr(TITLE), tr("ui.recipe_param", param=param))
        if not is_ok or not value.strip():
            return None
        given[param] = value.strip()
    return given


def add_file(window, guid: str, name: str, data: bytes) -> bool:
    """Save a new widget file into the project, list it and open it; False when it could not be saved."""
    game = window.game
    if game is None:
        return False
    path = f"{game.m_files.m_prefix}{guid}"
    try:
        buildnote.keep(window, path, data)
    except OSError as exc:
        dialogs.save_failed(window, tr(TITLE), exc)
        return False
    game.m_files.lay_over({path: data})
    game.m_files.m_users.setdefault(guid, []).append(("", name))
    window._fill_files()
    window.open_file(guid)
    return True


def make(window, name: str) -> tuple[str, str, recipes.SRecipe] | None:
    """Make a new file of the project from the recipe ``name`` and open it; its GUID, name and recipe, or None when
    the person cancels or the file could not be made."""
    recipe = catalogue(window).get(name)
    if recipe is None or window.game is None:
        return None
    file_name, is_ok = QInputDialog.getText(window, tr(TITLE), tr("ui.recipe_name"))
    if not is_ok or not file_name:
        return None
    params = ask_params(window, recipe)
    if params is None:
        return None
    try:
        guid, data = constructor.new_file(window.game.m_files, recipe, window.project().mod_id, file_name, params)
    except ValueError as exc:
        QMessageBox.warning(window, tr(TITLE), str(exc))
        return None
    if not add_file(window, guid, file_name, data):
        return None
    window.statusBar().showMessage(tr("ui.recipe_made", name=file_name, recipe=recipe.title))
    table = getattr(window.game, "m_table", None)
    found = constructor.saved_problems(rules(), window.game.m_files, data, table.name if table is not None else None)
    if found:
        QMessageBox.warning(window, tr(TITLE), tr("ui.save_rules_found", problems="\n".join(found)))
    return guid, file_name, recipe


def choose(window) -> None:
    """File > New from a recipe: the person picks one of the registered recipes (File menu, with a file open too)."""
    found = catalogue(window)
    if window.game is None or not found:
        window.statusBar().showMessage(tr("ui.item_no_recipe"))
        return
    names = sorted(found, key=lambda key: found[key].title.lower())
    titles = [found[key].title for key in names]
    title, is_ok = QInputDialog.getItem(window, tr(TITLE), tr("ui.recipe_choose"), titles, 0, False)
    if is_ok and title in titles:
        make(window, names[titles.index(title)])
