"""What a file already holds that a new object must not repeat: GUIDs, UniqueIds and instance names.

``used_guids(root)`` and ``used_unique_ids(root)`` read them off the tree, ``unused_id(base, used, *parts)`` salts a
stable UniqueId until it is free, ``unique_name(root, base, own)`` gives an instance name the file does not have yet
(the live link matches widgets by name). ``uidoc.CUiDoc`` uses all of them; docs/apps/ui-editor.md, "Names and ids".
"""

from __future__ import annotations

import zlib

from ..formats import phoenixedit, phoenixfields
from . import elements


def used_guids(node: dict) -> set[bytes]:
    """The GUIDs of every object of the subtree that has one (instances, animations, group templates, the root)."""
    return {item["guid"] for item in phoenixedit.walk(node) if item.get("guid")}


def used_unique_ids(root: dict) -> set[int]:
    """Every UniqueId the tree holds (properties, components, effects, and the ids a path names)."""
    found: set[int] = set()
    for item in phoenixedit.walk(root):
        if phoenixedit.has_field(item, "UniqueId"):
            value = phoenixfields.get(item, "UniqueId")
            if value:
                found.add(int(value))
    return found


def unused_id(base: int, used: set[int], *parts: str) -> int:
    """``phoenixedit.unique_id(base, *parts)``; where the file holds it already, the same with a number added to the
    parts until it is free."""
    salt = 0
    while True:
        value = phoenixedit.unique_id(base, *parts, *((str(salt),) if salt else ()))
        if value not in used:
            return value
        salt += 1


def unique_name(root: dict, base: str, own: dict | None = None) -> str:
    """``base`` where no instance of the file (``own`` apart: the one being renamed) has it, else ``base_2``,
    ``base_3`` ... (a name is taken by its text and by its ``NameCrc``, the only thing some layouts store)."""
    names: set[str] = set()
    crcs: set[int] = set()
    for element in elements.tree(root).walk():
        if element.kind == "template" or element.node is own:
            continue
        name = phoenixedit.object_name(element.node)
        if name:
            names.add(name)
        crc = phoenixfields.get(element.node, "NameCrc") if phoenixedit.has_field(element.node, "NameCrc") else None
        if crc:
            crcs.add(int(crc) & 0xFFFFFFFF)
    candidate, number = base, 1
    while candidate in names or zlib.crc32(candidate.encode("utf-8")) in crcs:
        number += 1
        candidate = f"{base}_{number}"
    return candidate
