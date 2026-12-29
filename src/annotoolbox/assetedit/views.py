"""Saved balancing views: a name and the value paths of a SBalancingView's columns, kept per game in a small JSON file
(``<project>/asset-views/<game>.json``), so a table of "Building/Upkeep, Product/Price" comes back with one pick.
Stdlib only.

``CViewStore.load`` reads the file (a missing or damaged one shows no views), ``put`` and ``remove`` change it,
``save`` writes it, but never over a file that did not read (``suite.carry``). ToolOne keeps its views
as XML files of its own; those are not read.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from ..infra.i18n import tr
from ..suite import carry

ASSET_VIEWS = "asset-views"  # the folder of a project (or workspace) that holds the files


@dataclass
class SBalancingView:
    name: str
    columns: list[str]
    template: str = ""  # the template of the assets it was made for (a hint, not a filter)

    def label(self) -> str:
        return f"{self.name} ({self.template})" if self.template else self.name


@dataclass
class CViewStore:
    m_path: Path | None = None
    m_views: dict[str, SBalancingView] = field(default_factory=dict)
    m_doc: carry.SDoc | None = None  # what the file was when read: a damaged one is never saved over
    m_removed: set[str] = field(default_factory=set)  # views removed since the last save: not taken back from the file

    @classmethod
    def load(cls, path: Path) -> CViewStore:
        store = cls(path)
        store.m_doc = doc = carry.open("assetviews", Path(path))
        try:
            for row in (raw for raw in doc.data.get("views", []) if isinstance(raw, dict)):
                columns = [str(column) for column in row.get("columns", []) if str(column).strip()]
                if str(row.get("name", "")).strip() and columns:
                    store.m_views[row["name"]] = SBalancingView(row["name"], columns, str(row.get("template", "")))
        except (AttributeError, TypeError):  # views that are no list of rows: the file is kept as it is
            store.m_views.clear()
            store.m_doc = replace(
                doc, state=carry.DAMAGED, reason=tr("common.project_file_not_read", path=path, error="views")
            )
        return store

    @property
    def is_read_only(self) -> bool:
        """Whether the file is a newer Toolbox's: its views are shown, none is saved."""
        return self.m_doc is not None and self.m_doc.is_read_only

    @property
    def note(self) -> str:
        """The sentence that says why the views are read-only ("" when they are not)."""
        return self.m_doc.reason if self.is_read_only and self.m_doc is not None else ""

    @property
    def names(self) -> list[str]:
        return sorted(self.m_views, key=str.lower)

    def put(self, name: str, columns: list[str], template: str = "") -> SBalancingView:
        """Save ``columns`` as view ``name`` (an existing view of that name is replaced)."""
        name = name.strip()
        columns = [column.strip() for column in columns if column.strip()]
        if not name or not columns:
            raise ValueError("a view needs a name and at least one value path")
        self.m_views[name] = SBalancingView(name, columns, template)
        self.m_removed.discard(name)
        return self.m_views[name]

    def remove(self, name: str) -> bool:
        self.m_removed.add(name)
        return self.m_views.pop(name, None) is not None

    def _write(self, path: Path, over: carry.SDoc) -> None:
        views = [self.m_views[name] for name in self.names]
        rows = [{"name": view.name, "columns": view.columns, "template": view.template} for view in views]
        carry.save(path, {"views": rows}, over=over)
        self.m_doc = carry.open("assetviews", path)

    def save(self) -> None:
        """Write the views. A file someone else changed since it was read is read again and its views kept: the
        views of this store win by name, and a view removed here stays removed."""
        path = self.m_path
        if path is None:
            raise ValueError("no file to save the views to")
        try:
            self._write(path, self.m_doc or carry.open("assetviews", path))
        except carry.CProjectFileChanged:
            fresh = CViewStore.load(path)
            kept = {name: view for name, view in fresh.m_views.items() if name not in self.m_removed}
            self.m_views = {**kept, **self.m_views}
            self._write(path, fresh.m_doc or carry.open("assetviews", path))
        self.m_removed.clear()
