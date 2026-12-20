"""The viewer's file browser: a game's merged tree of folders and files (folders filled when opened), a search over
every path (all words, any order), a filter by kind, a "Not referenced" box (the files no other file names, once ``set_unreferenced`` has the list), and for
the file under the cursor every archive that carries it (the one it is read from first); the paths 117's archive map
takes away are a kind of their own.

``CFileBrowser(parent)`` is the entry: ``set_tree(tree, index)`` (a ``sources.gametree.CGameTree``, and its
``folder_index`` when it was built on a worker), the signals ``picked``
(a file selected) and ``opened`` (a file activated). ``KINDS`` names which suffixes each kind holds.
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QStackedWidget,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from ..exporting.kinds import suffixes
from ..infra.i18n import N_, number, tr
from ..suite.background import CBackground, CLatest
from .foldermodel import PATH_ROLE, CFolderModel

KINDS = {
    "All files": (),
    "Models": suffixes("model"),
    "Textures": suffixes("texture", "picture"),
    "Effects": suffixes("effect"),
    "Sounds": (
        *suffixes("sound", "bank"),
        ".sp",
        ".snd",
    ),  # and the older games' speech envelopes and timelines
    "Data": suffixes("data", "island", "text"),
}
KIND_TITLES = {
    "All files": N_("viewer.all_files"),
    "Models": N_("viewer.models"),
    "Textures": N_("viewer.textures"),
    "Effects": N_("common.effects"),
    "Sounds": N_("viewer.sounds"),
    "Data": N_("viewer.data"),
}
DELETED = N_("viewer.deleted_game")  # the kind that lists the paths the archive map takes away (117)
NOT_REFERENCED_TIP = N_("viewer.files_no_other_file_names")
SEARCH_SHOWN = 3000  # matches listed at most; the status says how many there were


def folder_index(paths: list[str]) -> dict[str, tuple[set[str], list[str]]]:
    """Folder (``a/b/``, "" for the top) -> (its subfolders' names, its files' names), from sorted paths."""
    index: dict[str, tuple[set[str], list[str]]] = {"": (set(), [])}
    for path in paths:
        parts = path.split("/")
        folder = ""
        for name in parts[:-1]:
            index.setdefault(folder, (set(), []))[0].add(name)
            folder += name + "/"
        index.setdefault(folder, (set(), []))[1].append(parts[-1])
    return index


def origin_text(tree, path: str) -> str:
    """Where a path is read from and which archives it overrides (or, deleted, which still carry it)."""
    found = tree.origins(path)
    if not tree.exists(path):
        return tr("viewer.deleted_archive_map_still", archives=", ".join(found) or "-")
    if not found:
        return tr("viewer.read_from_lower")
    also = "\n" + tr("viewer.also_overridden_archives", archives=", ".join(found[1:])) if len(found) > 1 else ""
    return tr("viewer.read_from_archive", archive=found[0]) + also


def matches(paths: list[str], text: str, suffixes: tuple[str, ...]) -> list[str]:
    """The paths holding every word of ``text`` (case blind) and ending in one of ``suffixes`` (any when empty)."""
    words = text.lower().split()
    return [path for path in paths if (not suffixes or path.endswith(suffixes)) and all(word in path for word in words)]


class CFileBrowser(QWidget):
    picked = Signal(str)
    opened = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.m_tree = None
        self.m_index: dict = {}
        self.m_search = QLineEdit(placeholderText=tr("viewer.search_paths_all_words"), clearButtonEnabled=True)
        self.m_kind = QComboBox()
        for name in KINDS:
            self.m_kind.addItem(tr(KIND_TITLES[name]), name)
        self.m_unreferenced_toggle = QCheckBox(tr("viewer.not_referenced"))
        self.m_unreferenced_toggle.setToolTip(tr(NOT_REFERENCED_TIP))
        self.m_unreferenced_toggle.hide()  # shown once the reference graph is there (``set_unreferenced``)
        self.m_unreferenced: list[str] = []
        self.m_model = CFolderModel(self)
        self.m_view = QTreeView()
        self.m_view.setHeaderHidden(True)
        self.m_view.setUniformRowHeights(True)
        self.m_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.m_view.setModel(self.m_model)
        self.m_found = QListWidget()
        self.m_found.setUniformItemSizes(True)
        self.m_pages = QStackedWidget()
        self.m_pages.addWidget(self.m_view)
        self.m_pages.addWidget(self.m_found)
        self.m_origin = QLabel(wordWrap=True)
        top_row = QHBoxLayout()
        top_row.addWidget(self.m_search, 1)
        top_row.addWidget(self.m_kind)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addLayout(top_row)
        layout.addWidget(self.m_unreferenced_toggle)
        layout.addWidget(self.m_pages, 1)
        layout.addWidget(self.m_origin)
        self._m_origins = CLatest(CBackground(self))  # the origin line of the file picked last
        self._m_timer = QTimer(self, singleShot=True, interval=250)
        self._m_timer.timeout.connect(self._run_search)
        self.m_search.textChanged.connect(lambda _t: self._m_timer.start())
        self.m_kind.currentIndexChanged.connect(lambda _i: self._refresh())
        self.m_unreferenced_toggle.toggled.connect(lambda _on: self._refresh())
        self.m_view.expanded.connect(self.m_model.fill)
        self.m_view.selectionModel().currentChanged.connect(lambda cur, _prev: self._pick(cur.data(PATH_ROLE)))
        self.m_view.activated.connect(lambda index: self._open(index.data(PATH_ROLE)))
        self.m_found.currentTextChanged.connect(self._pick)
        self.m_found.itemActivated.connect(lambda item: self._open(item.text()))

    def set_tree(self, tree, index: dict | None = None) -> None:
        """Browse ``tree`` (a ``CGameTree``), from its top folder. ``index``: its ``folder_index``, built off the
        window's thread (hundreds of thousands of paths take about a second); made here when missing."""
        self.m_tree = tree
        self._m_origins.cancel()  # an origin line of the tree before belongs to no row of this one
        self.m_unreferenced = []
        self.m_unreferenced_toggle.blockSignals(True)
        self.m_unreferenced_toggle.setChecked(False)
        self.m_unreferenced_toggle.blockSignals(False)
        self.m_unreferenced_toggle.hide()
        self.m_index = folder_index(tree.m_paths) if index is None else index
        self.m_kind.blockSignals(True)
        if self.m_kind.findData(DELETED) < 0 and tree.m_deleted:
            self.m_kind.addItem(tr(DELETED), DELETED)
        elif self.m_kind.findData(DELETED) >= 0 and not tree.m_deleted:
            self.m_kind.removeItem(self.m_kind.findData(DELETED))
        self.m_kind.blockSignals(False)
        self._refresh()

    def set_unreferenced(self, paths: list[str] | None) -> None:
        """The files no reference was found for (``refgraph``): the "Not referenced" box filters to them; ``None``
        hides the box (no graph yet, or another game)."""
        self.m_unreferenced = sorted(paths or [])
        self.m_unreferenced_toggle.blockSignals(True)
        self.m_unreferenced_toggle.setChecked(False)
        self.m_unreferenced_toggle.blockSignals(False)
        self.m_unreferenced_toggle.setVisible(paths is not None)
        self.m_unreferenced_toggle.setText(tr("viewer.not_referenced_count", count=number(len(self.m_unreferenced))))
        if self.m_tree is not None:
            self._refresh()

    def pool(self) -> list[str]:
        """The paths the filters start from: the deleted ones, the unreferenced ones (box checked) or every file."""
        if self.m_tree is None:
            return []
        if self.m_kind.currentData() == DELETED:
            return self.m_tree.m_deleted
        return self.m_unreferenced if self.m_unreferenced_toggle.isChecked() else self.m_tree.m_paths

    def _refresh(self) -> None:
        if (
            self.m_search.text().strip()
            or self.m_kind.currentData() == DELETED
            or self.m_unreferenced_toggle.isChecked()
        ):
            self._run_search()
            return
        self._m_origins.cancel()  # the count line below replaces the origin line of a file picked before
        self.m_pages.setCurrentWidget(self.m_view)
        self.m_model.set_source(self.m_index if self.m_tree is not None else {}, self._suffixes())
        self.m_origin.setText(
            tr("viewer.name_count_files", name=self.m_tree.m_name, count=number(len(self.m_tree.m_paths)))
            if self.m_tree
            else ""
        )

    def _suffixes(self) -> tuple[str, ...]:
        return KINDS.get(self.m_kind.currentData(), ())

    def _run_search(self) -> None:
        text = self.m_search.text().strip()
        if self.m_tree is None:
            return
        if not text and self.m_kind.currentData() != DELETED and not self.m_unreferenced_toggle.isChecked():
            self._refresh()
            return
        self._m_origins.cancel()  # the search's count line replaces the origin line of a file picked before
        found = matches(self.pool(), text, self._suffixes())
        self.m_found.clear()
        self.m_found.addItems(found[:SEARCH_SHOWN])
        self.m_pages.setCurrentWidget(self.m_found)
        more = tr("viewer.first_n_shown", n=number(SEARCH_SHOWN)) if len(found) > SEARCH_SHOWN else ""
        self.m_origin.setText(tr("viewer.count_files_more", count=number(len(found)), more=more))

    def _pick(self, path) -> None:
        if not path or self.m_tree is None or path.endswith("/"):
            return
        self.m_origin.setText(path)
        # where the file comes from: the first ask reads every archive's entries (up to 13 s on 1800)
        tree = self.m_tree
        self._m_origins.run(lambda: origin_text(tree, path), lambda text: self._origin_read(path, text))
        if self.m_tree.exists(path):
            self.picked.emit(path)

    def _origin_read(self, path: str, text) -> None:
        if not isinstance(text, Exception):  # no archive list: the path alone stays
            self.m_origin.setText(f"{path}\n{text}")

    def _open(self, path) -> None:
        if path and not path.endswith("/"):
            self.opened.emit(path)

    def reveal(self, path: str) -> None:
        """Show ``path`` in the tree: its folders opened, its row selected."""
        if self.m_tree is None or not self.m_tree.exists(path):
            return
        self.m_search.clear()
        self._m_timer.stop()  # the cleared search must not rebuild the tree under the row
        self._refresh()
        row = self.m_model.row_of(path)
        if not row.isValid():
            return
        ancestors, parent = [], row.parent()
        while parent.isValid():
            ancestors.append(parent)
            parent = parent.parent()
        for folder in reversed(ancestors):
            self.m_view.expand(folder)
        self.m_view.setCurrentIndex(row)
        self.m_view.scrollTo(row)
