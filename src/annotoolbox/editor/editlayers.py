"""Edit layers: named groups of objects a mapper makes (a town, the cliffs of one bay), hidden or locked together.

``CEditLayers`` keeps them in the edit file under ``layers`` (``{name: {"hidden": bool, "locked": bool, "members":
[keys]}}``); an object placed in the editor carries its layer in its own record (``"layer"``), as its key is not
stable across a save. The island build reads neither. Every change is one step of the undo stack; ``hides`` and
``locked`` are what the view and the selection ask (island-editor "Full spec").
"""

from __future__ import annotations

from collections.abc import Iterable

from ..infra.i18n import tr
from ..islandkit.editsession import CEditSession, SEntry
from ..islands.editmodel import copy_json
from ..suite.document.undo import SCommand


class CEditLayers:
    def __init__(self, session: CEditSession) -> None:
        self.m_session = session
        self.m_edits = session.m_edits

    @property
    def table(self) -> dict:
        """The layers; an island without any keeps its edit file free of the key until one is made."""
        if "layers" not in self.m_edits:
            return {}
        return self.m_edits["layers"]

    def names(self) -> list[str]:
        return list(self.table)

    def layer_of(self, entry: SEntry) -> str | None:
        if entry.added is not None:
            return entry.added.get("layer")
        return next((layer_name for layer_name, row in self.table.items() if entry.key in row["members"]), None)

    def members(self, name: str) -> list[SEntry]:
        return [entry for entry in self.m_session.m_entries if entry.is_alive and self.layer_of(entry) == name]

    def hides(self, entry: SEntry) -> bool:
        name = self.layer_of(entry)
        return bool(name and self.table.get(name, {}).get("hidden"))

    def locked(self, entry: SEntry) -> bool:
        name = self.layer_of(entry)
        return bool(name and self.table.get(name, {}).get("locked"))

    # changes, each one step of the undo stack
    def _snapshot(self) -> tuple:
        added = [
            (entry.added, entry.added.get("layer")) for entry in self.m_session.m_entries if entry.added is not None
        ]
        return copy_json(self.table), added

    def _put(self, snap: tuple) -> None:
        table, added = snap
        self.table.clear()
        self.table.update(copy_json(table))
        for record, layer in added:
            if layer is None:
                record.pop("layer", None)
            else:
                record["layer"] = layer

    def _change(self, label: str, action) -> None:
        if self.m_session.m_readonly:
            return
        self.m_edits.setdefault("layers", {})
        before = self._snapshot()
        action()
        after = self._snapshot()
        self.m_session.m_undo.push(SCommand(label, lambda: self._put(before), lambda: self._put(after)))

    def create(self, name: str) -> None:
        if not name or name in self.table:
            raise ValueError(tr("islands.layer_needs_new_name", name=repr(name)))
        self._change(tr("islands.new_layer_name", name=name), lambda: self.table.update({name: _row()}))

    def remove(self, name: str) -> None:
        """Take the layer away; its objects stay on the island without a layer."""

        def do():
            self.table.pop(name, None)
            for entry in self.m_session.m_entries:
                if entry.added is not None and entry.added.get("layer") == name:
                    entry.added.pop("layer")

        self._change(tr("islands.remove_layer_name", name=name), do)

    def assign(self, entries: Iterable[SEntry], name: str | None) -> None:
        """Put ``entries`` on the layer ``name`` (made when new), or on none."""
        rows = [entry for entry in entries if entry.kind != "tree"]

        def do():
            if name is not None:
                self.table.setdefault(name, _row())
            for entry in rows:
                for row in self.table.values():
                    if entry.key in row["members"]:
                        row["members"].remove(entry.key)
                if entry.added is not None:
                    if name is None:
                        entry.added.pop("layer", None)
                    else:
                        entry.added["layer"] = name
                elif name is not None:
                    self.table[name]["members"].append(entry.key)

        self._change(tr("islands.to_layer_name", name=name) if name else tr("islands.off_layer"), do)

    def set_flag(self, name: str, flag: str, is_on: bool) -> None:
        """Hide (``hidden``) or lock (``locked``) a layer."""
        if flag not in ("hidden", "locked"):
            raise ValueError(flag)
        if is_on:
            label = tr("islands.hide_name", name=name) if flag == "hidden" else tr("islands.lock_name", name=name)
        else:
            label = (
                tr("islands.hidden_off_name", name=name)
                if flag == "hidden"
                else tr("islands.locked_off_name", name=name)
            )
        self._change(label, lambda: self.table[name].update({flag: is_on}))


def _row() -> dict:
    return {"hidden": False, "locked": False, "members": []}
