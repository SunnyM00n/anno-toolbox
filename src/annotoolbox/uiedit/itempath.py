"""The "Phoenix lacks this" path in the UI editor's window (Qt): the project's items of ours, and the steps that make one.

``opened`` reads the project's catalogue when a game opens (and seeds it from the extensions); ``start`` asks what the
item adds, shows what the library and the game already offer for it (the gap search), makes the item from a recipe
and registers it with its manifest. docs/ui-editor-rework.md, section 7; docs/apps/ui-editor.md, "Toolbox items".
"""

from __future__ import annotations

from PySide6.QtWidgets import QInputDialog, QMessageBox

from ..formats import phoenixread
from ..infra.i18n import tr
from ..suite import carry
from ..suite.apps import features
from ..uiengine import constructor, gapsearch, items, projectpart
from . import modelpage, projectfiles, recipemaker

TITLE = "ui.dialog_title"


def opened(window, game, project, key: str) -> None:
    """The project's items for the game that was just opened, with the seeds the extensions offer for its source."""
    game.m_items = items.CCatalogue.load(projectpart.sidecar(project, key, "items"))
    modelpage.opened(window, project, key)  # the fields of ours and the sample sets of the project
    for spec in features.extensions(features.UI_ITEMS).values():
        if window.m_source.key in spec.kinds:
            game.m_items.seed(items.from_dict(record) for record in spec.manifests())


def held(window) -> frozenset[str]:
    """The GUIDs of the library's items and the game's files: what a new item's GUID must not meet."""
    game = window.game
    return frozenset({*game.m_library.m_items, *(entry.key.lower() for entry in game.m_files.of_kind("WI"))})


def titles(window) -> dict[str, str]:
    """The game's widget files by GUID with their titles, for the gap search."""
    files = window.game.m_files
    return {entry.key: files.title(entry.key) for entry in files.of_kind("WI")}


def _choose(window, label: str, choices: list[str], current: int = 0) -> int | None:
    """The index of the choice made, None when the person cancels."""
    chosen, is_ok = QInputDialog.getItem(window, tr(TITLE), label, choices, current, False)
    return choices.index(chosen) if is_ok and chosen in choices else None


def start(window) -> None:
    """Search first, then make: what the item adds, the candidates, the recipe, the file, the manifest."""
    game = window.game
    if game is None:
        return
    purpose, is_ok = QInputDialog.getText(window, tr(TITLE), tr("ui.item_purpose"))
    if not is_ok or not purpose.strip():
        return
    found = gapsearch.find(purpose, game.m_library, titles(window), game.m_items.m_items.values())
    if found:
        rows = [f"[{each.layer}] {each.title}" for each in found] + [tr("ui.item_none_fits")]
        picked = _choose(window, tr("ui.item_candidates"), rows, len(found))
        if picked is None:
            return
        if picked < len(found):
            window.statusBar().showMessage(tr("ui.item_uses_existing", title=found[picked].title))
            return
    catalogue = recipemaker.catalogue(window)
    if not catalogue:
        QMessageBox.information(window, tr(TITLE), tr("ui.item_no_recipe"))
        return
    names = sorted(catalogue, key=lambda name: catalogue[name].title.lower())
    which = 0 if len(names) == 1 else _choose(window, tr("ui.item_recipe"), [catalogue[name].title for name in names])
    if which is None:
        return
    before = held(window)
    made = recipemaker.make(window, names[which])
    if made is not None:
        register(window, purpose.strip(), [each.guid for each in found], made, before)


def register(window, purpose: str, searched: list[str], made, before: frozenset[str]) -> bool:
    """Put the file just made into the catalogue with its manifest and keep the catalogue; False when the manifest is
    refused (the reasons are told)."""
    guid, name, recipe = made
    game = window.game
    schema = game.m_files.m_schema
    root = phoenixread.load(game.m_files.read(guid), schema).m_root
    layers_searched = (tr("ui.layer_library"), tr("ui.layer_game"), tr("ui.layer_ours"))
    manifest = items.SManifest(
        name,
        guid,
        purpose,
        (items.SGapStep(purpose, layers_searched, tuple(searched), items.NONE_FITS),),
        items.made_of(root, before, guid),
        sources=(window.m_source.key,),
        evidence=constructor.weakest_tag(recipe),
        recipe=recipe.name,
    )
    try:
        game.m_items.add(manifest, before)
    except ValueError as exc:
        QMessageBox.warning(window, tr(TITLE), str(exc))
        return False
    try:
        game.m_items.save(projectpart.sidecar(window.project(), game.m_key, "items"))
    except carry.CProjectFileError as exc:  # the item stays in the window
        projectfiles.tell_refused(window, exc)
    from . import gallery

    gallery.refill(window)
    window.statusBar().showMessage(tr("ui.item_made", name=name))
    return True
