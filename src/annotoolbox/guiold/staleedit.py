"""The part of a dialog edit the game's files still have a place for.

``current(old, edit)`` gives the edit without what names a file or a widget the install no longer has (the game was
updated, or the edit was made on another build) and a line for each thing left out, so one gone widget never fails the
rest of a dialog or a build. Rule breaks that are not a missing target stay for ``guicheck2070`` to refuse.
docs/ui/old-gui-writer.md.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .gui2070 import CGuiFileError
from .guiedit2070 import SGuiEdit

if TYPE_CHECKING:
    from .files import COldGui


def _uids(old: COldGui, file: str, cache: dict[str, set[int] | None]) -> set[int] | None:
    """The ``UNIQUEID`` of every widget of ``file``; None where the install has no such file or it does not read."""
    if file not in cache:
        entry = old.m_entries.get(file)
        try:
            found = {w.uid for w in old.dialog(file).walk() if w.uid is not None} if entry is not None else None
        except (CGuiFileError, OSError, ValueError):
            found = None
        cache[file] = found
    return cache[file]


def current(old: COldGui, edit: SGuiEdit) -> tuple[SGuiEdit, list[str]]:
    """``edit`` without its stale parts, and what was left out as sentences (none: nothing was)."""
    cache: dict[str, set[int] | None] = {}
    made = {item.file for item in edit.new_files}  # a file the edit makes has no widget in the install, by design
    left: list[str] = []

    def keeps(kind: str, file: str, uid: int) -> bool:
        if file in made:
            return True
        found = _uids(old, file, cache)
        if found is None:
            left.append(f"{kind} of widget {uid} in {file}: the install has no such file")
        elif uid not in found:
            left.append(f"{kind} of widget {uid} in {file}: the widget is gone")
        return found is not None and uid in found

    changes = [item for item in edit.changes if keeps("change", item.file, item.uid)]
    hidden = [item for item in edit.hidden if keeps("hiding", item.file, item.uid)]
    additions = [item for item in edit.additions if keeps("addition", item.file, item.parent)]
    return replace(edit, changes=changes, hidden=hidden, additions=additions), left
