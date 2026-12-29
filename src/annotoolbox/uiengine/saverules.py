"""The rules a UI file is checked by before it is saved, with no Qt: the faults the game does not report, it just stops.

``findings(root, ...)`` is the entry (a decoded widget file's or scene's root); each finding says which rule, in words,
and whether it refuses the save (the game would wait on the scene) or only warns. ``constructor.saved_problems`` runs
them beside the rules an extension registered (``features.UI_SAVE_RULES``). The engine facts behind each rule:
docs/formats/phoenix-scene-format.md.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Collection
from dataclasses import dataclass

from ..formats import phoenixedit, phoenixfields
from ..infra.i18n import tr
from . import bindings, innerrefs, listlayout, valuerefs
from .components import dragdrop

# a scene's call the game raises and the answer it waits for, by the last names of their data paths
HANDSHAKES = {"ShowIn": "ShowIn_Completed", "HideOut": "HideOut_Completed", "RequestChange": "ChangeReady"}
Names = Callable[[int], str]  # a data field's id -> its name ("" where unknown)


@dataclass(frozen=True)
class SFinding:
    """What one rule found: its ``rule``, the ``text`` that says what is wrong and what follows, and whether the
    save is refused (``is_refusal``) or only warned."""

    rule: str
    text: str
    is_refusal: bool = False


def _place(end: bindings.SEnd) -> tuple:
    """Where the field of a path end lives: the data object's steps and the ids above the field."""
    return (tuple(end.steps), tuple(end.ids[:-1]))


def handshake_findings(root: dict, name_of: Names) -> list[SFinding]:
    """A scene that reads ``ShowIn``, ``HideOut`` or ``RequestChange`` (bound as a source) must write the answer
    (``ShowIn_Completed``, ``HideOut_Completed``, ``ChangeReady``) into the same data object: the game waits for it, and
    without one the screen never shows, hides or changes [I: read from the shipped scenes, not seen in game]."""
    graph = bindings.read(root)
    written = {(_place(end), name_of(end.ids[-1])) for binding in graph.bindings for end in binding.targets if end.ids}
    found, seen = [], set()
    for binding in graph.bindings:
        for end in binding.sources:
            if end.kind != "path" or not end.ids or name_of(end.ids[-1]) not in HANDSHAKES:
                continue
            call = name_of(end.ids[-1])
            key = (_place(end), call)
            if key in seen or (_place(end), HANDSHAKES[call]) in written:
                continue
            seen.add(key)
            found.append(
                SFinding("handshake", tr("ui.save_rule_answer_missing", call=call, answer=HANDSHAKES[call]), True)
            )
    return found


def inner_guids(root: dict) -> set[str]:
    """The GUIDs of the objects inside a file (instances at any depth, group templates, animations), not the file's own."""
    own = str(uuid.UUID(bytes_le=root["guid"])) if root.get("guid") else None
    return {guid for guid in innerrefs.held_by_guid(root) if guid != own}


def shared_guid_findings(root: dict, held_elsewhere: Collection[str]) -> list[SFinding]:
    """A warning when objects inside the file carry GUIDs another file already defines (``held_elsewhere``: the
    ``inner_guids`` of the files it may be copied from): two loaded files that define one object GUID are read as a
    cycle, so a copy of a shipped file needs GUIDs of its own."""
    shared = sorted(inner_guids(root) & set(held_elsewhere))
    if not shared:
        return []
    return [SFinding("shared guid", tr("ui.save_rule_shared_guid", n=len(shared), guid=shared[0]))]


def list_item_findings(files, root: dict) -> list[SFinding]:
    """A warning when a list or grid file places other than exactly one item: the game draws the list from its one
    item, and with any other count nothing is drawn."""
    if listlayout.list_kind(files, root) not in ("list", "grid"):
        return []
    count = len(phoenixedit.objects(root, "WidgetInstances"))
    return [SFinding("list items", tr("ui.save_rule_list_items", n=count))] if count != 1 else []


def _typed_values(root: dict, property_id: int) -> list[object]:
    """The values the file's instances store for the property ``property_id`` of a component (the last id of the path)."""
    return [
        phoenixfields.get(value, "Value")
        for _owner, value in valuerefs.values_of(root)
        if (phoenixfields.get(value, "PropertyIdPath") or [None])[-1] == property_id
    ]


def drag_types(root: dict) -> list[object]:
    """The drag types the file's drag sources store (``DragType``), as stored: what a drop zone of the scene can take."""
    found: list[object] = []
    for value in _typed_values(root, dragdrop.D_TYPE):
        if not _is_invalid(value) and value not in found:
            found.append(value)
    return found


def _is_invalid(value: object) -> bool:
    return value == dragdrop.INVALID or (isinstance(value, tuple) and dragdrop.INVALID in value)


def drop_zone_findings(root: dict, offered: Collection[object]) -> list[SFinding]:
    """A warning for each drop zone value (``AllowedDragType``) that no drag source offers: ``offered`` is the
    ``drag_types`` of the scene and of the files of the project it may be dropped from. Nothing can be dropped on such a
    zone. It only warns: a source may live in a file the project does not hold [I]."""
    taken = list(offered)
    return [
        SFinding("drop zone", tr("ui.save_rule_drop_type", type=_shown(value)))
        for value in _typed_values(root, dragdrop.Z_ALLOWED)
        if not _is_invalid(value) and value not in taken
    ]


def _shown(value: object) -> str:
    """A stored value as the person reads it: a number in hex (a typed value shows its number), else as written."""
    number = value[-1] if isinstance(value, tuple) and value else value
    return f"0x{number:08X}" if isinstance(number, int) and not isinstance(number, bool) else str(value)


def findings(
    root: dict,
    names: Names,
    files=None,
    held_elsewhere: Collection[str] | None = None,
    offered_drags: Collection[object] | None = None,
) -> list[SFinding]:
    """Every rule over ``root``; ``names`` gives the game's name of a data field's id. The rules that need more run
    when it is given: the list rule with the game's ``files``, the shared-GUID rule with the GUIDs of the other files
    (``held_elsewhere``), the drop zone rule with the drag types the project offers (``offered_drags``, the
    ``drag_types`` of its files and this one's)."""
    found = handshake_findings(root, names)
    if files is not None:
        found += list_item_findings(files, root)
    if held_elsewhere is not None:
        found += shared_guid_findings(root, held_elsewhere)
    if offered_drags is not None:
        found += drop_zone_findings(root, offered_drags)
    return found


def refusals(found: list[SFinding]) -> list[SFinding]:
    """The findings that refuse the save."""
    return [item for item in found if item.is_refusal]
