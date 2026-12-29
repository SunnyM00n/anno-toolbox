"""The kind of a scene's data field that a binding end reads, from the game's class tables.

``data_kind(info, index)`` gives bool, number or string for the end ``index`` of a file when it is a path below a
game object property of the file; the rules that hold a text away from a whole number use it.
"""

from __future__ import annotations

from functools import lru_cache

from . import fieldtypes
from .fileinfo import CFileInfo
from .gamedata import CFieldTable

SELF_PATH = [(1, None)]  # the data path of the file's own properties


@lru_cache(maxsize=1)
def field_names() -> CFieldTable:
    """The names of the installed build's data fields (the table shipped with the Toolbox)."""
    return CFieldTable.load(None, game="anno117")


def data_kind(info: CFileInfo, index: int) -> str | None:
    """The kind (``fieldtypes``: bool, number, string) of the scene's data field that the binding end ``index`` of a file
    reads, from the game's class tables by the field names; None where the end is no such path or they do not type it."""
    try:
        end = info.end(index)
    except IndexError:  # an index the file lacks: the ends rule names it
        return None
    if end is None or end[0] != SELF_PATH or len(end[1]) < 2 or end[1][0] not in info.m_classes:
        return None
    names = tuple(field_names().name(uid) for uid in end[1][1:])
    for start in range(len(names)):
        if names[start] and (kind := fieldtypes.kind_of(fieldtypes.roots_with({names[start]}), names[start:])):
            if start == len(names) - 1 and _is_ambiguous(names[start]):
                continue  # a lone name that classes type differently: the file does not say which class it is
            return kind
    return None


def _is_ambiguous(name: str) -> bool:
    """Whether the classes that hold a field ``name`` type it as more than one kind (``ShipState`` is a text of one class
    and an enum of another)."""
    kinds = {fieldtypes.kind_of([root], (name,)) for root, fields in fieldtypes.types().items() if name in fields}
    return len(kinds) > 1
