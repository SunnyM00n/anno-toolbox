"""The file browser's tree of folders and files, its folders filled when opened and a long folder over several turns of
the event loop.

``CFolderModel`` is the entry: ``set_source(index, suffixes)`` takes a ``browser.folder_index`` and the suffixes a kind
filter keeps, ``fill(index)`` fills the folder a view opened, ``row_of(path)`` fills what a path needs and gives its
row's index. A folder of 57,000 files shows its first rows at once and gets the rest in chunks
(viewer-performance.md "Built: the file browser's folder model").
"""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, Qt, QTimer
from PySide6.QtGui import QStandardItem, QStandardItemModel

PATH_ROLE = 0x0100 + 1  # Qt.UserRole + 1: the full game path of a row; a folder's ends in "/"
FOLDER_ROLE = 0x0100 + 2  # whether a row is a folder still to fill
CHUNK_ROWS = 4000  # file rows made per turn of the event loop (about 10 ms)


class CFill:
    """The files of one folder not yet made into rows: the folder's item, their names and how many are made."""

    __slots__ = ("m_item", "m_names", "m_made")

    def __init__(self, item: QStandardItem, names: list[str]) -> None:
        self.m_item, self.m_names, self.m_made = item, names, 0


class CFolderModel(QStandardItemModel):
    """Folders first (sorted), then the files that pass the suffix filter, in the index's order. A file's row holds
    its name only; its path is its folder's and its name."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._m_index: dict[str, tuple[set[str], list[str]]] = {}
        self._m_suffixes: tuple[str, ...] = ()
        self._m_pending: dict[str, CFill] = {}  # a folder's path -> the files still to make

    def set_source(self, index: dict, suffixes: tuple[str, ...] = ()) -> None:
        """Show ``index`` (folder -> (its subfolders' names, its files' names)), keeping the files ending in
        ``suffixes`` (all when empty)."""
        self._m_pending = {}  # first: a chunk still waiting must not reach items that clear() deletes
        self.clear()
        self._m_index, self._m_suffixes = index, suffixes
        self._add_children(self.invisibleRootItem(), "")

    def fill(self, index: QModelIndex) -> None:
        """Make the rows of the folder at ``index`` when it is opened for the first time."""
        item = self.itemFromIndex(index)
        if item is None or not item.data(FOLDER_ROLE):
            return
        item.setData(False, FOLDER_ROLE)
        item.removeRows(0, item.rowCount())
        self._add_children(item, item.data(PATH_ROLE))

    def row_of(self, path: str) -> QModelIndex:
        """The index of the row of the file or folder ``path``, its folders and the files before it made first; an
        invalid index when the tree or the filter has no such row."""
        *ancestors, last = path.rstrip("/").split("/")
        parent, folder = self.invisibleRootItem(), ""
        for name in ancestors:
            parent = self._child_folder(parent, folder, name)
            if parent is None:
                return QModelIndex()
            folder += name + "/"
        subfolders = self._folders_of(folder)
        try:
            if path.endswith("/"):
                row = subfolders.index(last)
            else:
                position = self._names_of(folder).index(last)
                self._make_through(folder, position + 1)
                row = len(subfolders) + position
        except ValueError:
            return QModelIndex()
        return parent.child(row).index()

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        value = super().data(index, role)
        if value is None and int(role) == PATH_ROLE and index.isValid():  # a file's row holds its name only
            parent = index.parent()
            return (parent.data(PATH_ROLE) if parent.isValid() else "") + str(index.data(Qt.ItemDataRole.DisplayRole))
        return value

    def _folders_of(self, folder: str) -> list[str]:
        return sorted(self._m_index.get(folder, (set(), []))[0])

    def _names_of(self, folder: str) -> list[str]:
        files = self._m_index.get(folder, (set(), []))[1]
        return [name for name in files if name.endswith(self._m_suffixes)] if self._m_suffixes else files

    def _child_folder(self, parent: QStandardItem, folder: str, name: str) -> QStandardItem | None:
        """The row of the subfolder ``name`` of ``folder`` (whose item is ``parent``), its rows made."""
        subfolders = self._folders_of(folder)
        if name not in subfolders:
            return None
        item = parent.child(subfolders.index(name))
        self.fill(item.index())
        return item

    def _add_children(self, parent: QStandardItem, folder: str) -> None:
        rows = []
        for name in self._folders_of(folder):
            item = QStandardItem(name + "/")
            item.setData(folder + name + "/", PATH_ROLE)
            item.setData(True, FOLDER_ROLE)
            item.appendRow(QStandardItem(""))  # a placeholder, so the row can be opened
            rows.append(item)
        parent.appendRows(rows)
        state = CFill(parent, self._names_of(folder))
        self._m_pending[folder] = state
        self._make(folder, state, CHUNK_ROWS)

    def _make(self, folder: str, state: CFill, count: int) -> None:
        """Make ``count`` more rows of ``state``'s files; the rest comes on the next turn of the event loop."""
        names = state.m_names
        end = min(state.m_made + count, len(names))
        state.m_item.appendRows([QStandardItem(name) for name in names[state.m_made : end]])
        state.m_made = end
        if end >= len(names):
            self._m_pending.pop(folder, None)
        else:
            QTimer.singleShot(0, self, lambda: self._more(folder, state))

    def _more(self, folder: str, state: CFill) -> None:
        if self._m_pending.get(folder) is state:  # not made another way, and the model not cleared meanwhile
            self._make(folder, state, CHUNK_ROWS)

    def _make_through(self, folder: str, count: int) -> None:
        """Make the folder's file rows up to ``count`` of them at once (a row about to be selected)."""
        state = self._m_pending.get(folder)
        if state is not None and state.m_made < count:
            self._make(folder, state, count - state.m_made)
