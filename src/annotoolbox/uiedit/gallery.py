"""The UI editor's Gallery (Qt): the game's and the project's widget files as thumbnails, the basic kinds and the
Widget Library's items, by group and search; a tile is dragged into the preview or added by a double click.

``CGalleryPanel`` is the dock's widget; ``install(window)`` wires it, ``game_opened`` fills it and starts the
thumbnails, ``add_entry`` adds what a tile stands for (no question is asked). The entries are
``uiengine.galleryentries``, the pictures ``gallerythumbs``, the grid the core's ``suite.thumbgrid``.
docs/apps/ui-editor.md, "The Gallery".
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QMimeData, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QComboBox, QLineEdit, QMenu, QVBoxLayout, QWidget

from ..formats import phoenixedit
from ..infra.i18n import tr, trn
from ..suite import widgets
from ..suite.thumbgrid import CThumbGrid, STile
from ..uicore import framepick
from ..uicore.framepick import SSelection
from ..uiengine import designpick, elements, fields, gamelanguages, projectpart, uidoc, uifiles
from ..uiengine import galleryentries as entries_of
from ..uiengine.galleryentries import SEntry
from . import designselect, gallerythumbs, palettemime, startpage
from .uihost import APP

RECENT = 20  # [I] how many widget files "Recently used" keeps
SCENES_SHOWN = 12  # [I] how many using scenes a tile's tool tip names before it says how many more


class CGalleryPanel(QWidget):
    """``add(what, which)``: a tile was chosen (it is added at the view's centre); ``open_asked(key)`` and
    ``scenes_asked(key)``: its menu."""

    add = Signal(str, str)
    open_asked = Signal(str)
    scenes_asked = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.m_search = QLineEdit(placeholderText=tr("ui.gallery_search"))
        self.m_group = QComboBox()
        self.m_grid = CThumbGrid()
        self.m_entries: list[SEntry] = []
        self.m_recent: list[str] = []
        self.m_sources: dict[str, str] = {}  # a basic kind -> the game's file it is copied from, once looked up
        self.m_title: Callable[[str], str] = str  # a file's name as the game's instances give it (the window's)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        for part in (self.m_search, self.m_group, self.m_grid):
            column.addWidget(part)
        self.m_search.textChanged.connect(lambda _text: self._refill())
        self.m_group.activated.connect(lambda _row: self._refill())
        self.m_grid.chosen.connect(lambda entry: self.add.emit(entry.what, entry.which))
        self.m_grid.menu_asked.connect(self._menu)
        self.m_grid.m_mime = _mime

    def show_entries(self, found: list[SEntry], recent: list[str]) -> None:
        """Show ``found`` by group, the group picked before kept where it still has entries."""
        self.m_entries, self.m_recent = found, list(recent)
        picked = self.m_group.currentData()
        self.m_group.clear()
        for group in entries_of.groups(found, self.m_recent):
            self.m_group.addItem(tr(entries_of.GROUP_TITLES[group.key], n=len(group.entries)), group.key)
        self.m_group.setCurrentIndex(max(0, self.m_group.findData(picked)))
        self._refill()

    def shown(self) -> list[SEntry]:
        """The entries of the picked group that the search keeps, in the group's order."""
        groups = {group.key: group for group in entries_of.groups(self.m_entries, self.m_recent)}
        group = groups.get(self.m_group.currentData())
        return entries_of.search(group.entries, self.m_search.text()) if group is not None else []

    def _refill(self) -> None:
        sources = {kind: self.m_title(key) for kind, key in self.m_sources.items()}
        self.m_grid.set_tiles([STile(f"{entry.what}|{entry.which}", entry.title, tip_of(entry, sources), entry,
                                     entry.is_file) for entry in self.shown()])  # fmt: skip

    def menu_actions(self, entry: SEntry) -> list[tuple[str, Callable[[], None]]]:
        """A tile's menu: (text, what it does); a widget file's only."""
        if not entry.is_file:
            return []
        return [
            (tr("ui.gallery_open"), lambda: self.open_asked.emit(entry.which)),
            (tr("ui.gallery_show_scenes"), lambda: self.scenes_asked.emit(entry.which)),
            (tr("ui.gallery_copy_guid"), lambda: QGuiApplication.clipboard().setText(entry.which)),
        ]

    def _menu(self, entry: SEntry, point) -> None:
        actions = self.menu_actions(entry)
        if not actions:
            return
        menu = QMenu(self)
        for text, action in actions:
            menu.addAction(text, action)
        menu.exec(point)


def tip_of(entry: SEntry, sources: dict[str, str] | None = None) -> str:
    """A tile's tool tip: a widget file's GUID, widget type and the scenes that show it; a basic kind's meaning and
    where its copy comes from (``sources``: the game's file per kind, once it is looked up); a library item's
    description."""
    if entry.what == entries_of.INSTANCE:
        what = dict(entries_of.BASIC_KINDS)[entry.which]
        source = (sources or {}).get(entry.which)
        named = tr("ui.gallery_basic_source", file=source) if source else ""
        return "\n".join(part for part in (tr(what), tr("ui.gallery_basic_tip"), named) if part)
    if not entry.is_file:
        return entry.note
    scenes = list(entry.scenes[:SCENES_SHOWN])
    if len(entry.scenes) > SCENES_SHOWN:
        scenes.append(tr("ui.gallery_more", n=len(entry.scenes) - SCENES_SHOWN))
    used = trn("ui.gallery_used_scenes", len(entry.scenes))
    return "\n".join(part for part in (entry.title, entry.which, entry.note, used, ", ".join(scenes)) if part)


def _mime(tile: STile, image):
    """What a dragged tile carries into the preview: what it adds, and its picture for the ghost."""
    entry = tile.payload
    if not isinstance(entry, SEntry):
        return QMimeData()
    data = palettemime.palette_mime(entry.what, entry.which)
    if image is not None:
        data.setImageData(image)
    return data


# the window's side


def install(window) -> None:
    """The Gallery made for ``window`` (``window.gallery``) and wired: a chosen tile is added, its menu answered."""
    window.gallery = CGalleryPanel()
    window.gallery.add.connect(lambda what, which: add_entry(window, what, which))
    window.gallery.open_asked.connect(window.open_file)
    window.gallery.scenes_asked.connect(lambda key: show_scenes(window, key))


def game_opened(window) -> None:
    """Fill the Gallery from the open game and start its thumbnails: the maker (files of its own over the game's
    tree and the project's kept files) is made off the window's thread."""
    game, panel = window.game, window.gallery
    panel.m_grid.cancel()
    panel.m_grid.m_load = None
    panel.m_sources, panel.m_title = {}, game.m_files.title
    refill(window)
    project, key = window.project(), game.m_key
    language = gamelanguages.chosen(getattr(window.m_ctx, "m_defaults", None), getattr(window, "game_languages", None))
    view = gallerythumbs.SThumbView(language, panel.m_grid.m_tile_px)

    def make():
        saved = projectpart.EDITS.saved_files(project, key)
        overlay = {path: kept.read_bytes() for path, kept in saved.items()}
        return gallerythumbs.CThumbMaker(game.m_tree, game.m_files.m_cache, overlay, view)

    def made(maker) -> None:
        if game is not window.game or isinstance(maker, Exception):
            return
        window.m_thumbs = maker
        panel.m_grid.m_load = lambda tile: maker.load(tile.payload.which)
        panel.m_grid.forget_pictures()
        startpage.thumbs_ready(window)  # the start page's scenes are drawn by the same maker
        kinds = [kind for kind, _what in entries_of.BASIC_KINDS]
        window.m_background.run(
            lambda: maker.locked(lambda: {kind: uidoc.prototype_key(maker.m_files, kind) for kind in kinds}),
            sourced,
            window.m_is_layout_synchronous,
        )  # on the maker's own files: it may decode many before it finds a kind

    def sourced(found) -> None:
        """The game's file each basic kind is copied from is known: the tiles' tool tips name it."""
        if game is window.game and isinstance(found, dict):
            panel.m_sources = {kind: key for kind, key in found.items() if key}
            panel._refill()

    window.m_background.run(make, made, window.m_is_layout_synchronous)


def refill(window) -> None:
    """The Gallery's entries again: the index of who places which file was read, a file was kept or added."""
    if window.game is None:
        return
    recent = window.settings.apps.setdefault(APP, {}).get("gallery_recent", [])
    found = entries_of.entries(window.game.m_files, window.game.m_library)
    window.gallery.show_entries(found, recent if isinstance(recent, list) else [])


def show_scenes(window, key: str) -> None:
    """A widget file's using scenes as a list to open one from; the status bar says so where no scene shows it."""
    files = window.game.m_files
    scenes = entries_of.scenes_using(files).get(key, ())
    if not scenes:
        window.statusBar().showMessage(tr("ui.gallery_no_scene", name=files.title(key)))
        return
    title = tr("ui.gallery_scenes_of", name=files.title(key))
    chosen = widgets.pick_from_list(
        window, title, "", lambda text: [(scene, scene) for scene in scenes if text.lower() in scene.lower()]
    )
    if chosen:
        window.open_file(chosen)


def add_entry(window, what: str, which: str, point: tuple[float, float] | None = None) -> None:
    """Add what a tile stands for: a basic kind or a container that places a widget file, at ``point`` of the
    reference space (None: the view's centre) in the file or group it lands in; a component or an effect onto the
    selected element. Nothing is asked."""
    if window.doc is None or window.m_top is None or window.doc.kind not in uifiles.EDITABLE:
        return
    if what in (entries_of.INSTANCE, entries_of.FILE):
        _add_instance(window, what, which, point)
    elif what in entries_of.ATTACHED and window.m_selected is not None:
        item = window.game.m_library.m_items.get(which)
        name, node = item.name if item else which[:8], window.m_selected.node
        window._edit(lambda doc: (doc.add_component if what == "Component" else doc.add_effect)(node, which, name))
    else:
        window.statusBar().showMessage(tr("ui.select_element_first_widget_types"))


def _add_instance(window, what: str, which: str, point: tuple[float, float] | None) -> None:
    doc, top, files = designselect.edited_doc(window), designselect.edited_top(window), window.game.m_files
    if doc is None or top is None:  # the entered file is still being read as a document
        window.statusBar().showMessage(tr("ui.opening_name", name=files.title(window.m_edited[0])))
        return
    view, level = window.preview, window.m_selection.level
    if point is None:
        centre = view.to_ref(view.rect().center().toPointF())
        point = (centre.x(), centre.y())
    areas = view.m_pick.m_areas
    group = framepick.drop_target(areas, framepick.under(areas, *point), level)
    found = designpick.resolve(files, window.doc.m_key, window.m_top, SSelection(level, group)) if group else None
    parent = found[2] if found is not None and found[2] is not None else top
    scale = window.m_ctx.m_root_scale if window.m_ctx is not None else (1.0, 1.0)
    x, y = framepick.drop_point(areas, (group if parent is not top else None) or level, *point, scale)
    kind = "container" if what == entries_of.FILE else which
    name = (entries_of.instance_name(files, which) if what == entries_of.FILE else "") or f"New{kind.title()}"
    node = doc.new_instance(kind, name)  # a copy of one the game ships
    copied_from = doc.m_copied_from
    if what == entries_of.FILE:
        fields.set_value(node, "Template", which)
    for field, value in (("AnchorPoint", 0), ("PivotPoint", (0.0, 0.0, 0.0))):  # the point is the top left corner's
        if phoenixedit.has_field(node, field):
            fields.set_value(node, field, value)
    fields.set_value(node, "Position", (float(x), float(y), 0.0))
    guid = elements.SElement(node, kind).guid

    def add(edited) -> None:
        edited.refuse_cycles(node)  # before the selection moves to an element that is not made
        window.m_selection = SSelection(level, (*level, (guid, None)))  # the new element is the selection
        edited.add_instance(parent, node, name)

    window._edit(add, doc)
    if what == entries_of.FILE:
        state = window.settings.apps.setdefault(APP, {})
        state["gallery_recent"] = entries_of.used_last(state.get("gallery_recent", []), which, RECENT)
        window.gallery.show_entries(window.gallery.m_entries, state["gallery_recent"])  # "Recently used" follows
    source = files.title(copied_from) if copied_from else tr("ui.gallery_no_source")
    window.statusBar().showMessage(tr("ui.gallery_added", name=name, kind=kind, file=source))
