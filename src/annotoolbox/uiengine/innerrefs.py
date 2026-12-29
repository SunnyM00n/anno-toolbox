"""The references a widget file or a scene holds inside itself, checked: the instances its data objects name, the ends
its bindings and animation tracks use, and the group templates its instances show.

``check(root)`` is the entry (a decoded file's root, as ``phoenixread.load(data, schema).m_root``); ``check_bytes`` reads
the bytes first. An issue is an ``error`` (the game would meet a reference that resolves nowhere or to the wrong end: the
file must not be written) or an ``info`` (an orphaned group template: harmless, left in the file). The editor's save and
``mod lint`` (U07) both use it. docs/formats/phoenix-scene-format.md, "Binding ends".
"""

from __future__ import annotations

import struct
import uuid
from collections import Counter
from dataclasses import dataclass
from typing import Any

from ..formats import phoenix, phoenixedit, phoenixfields, phoenixread
from ..infra.i18n import N_, english, tr, trn
from . import bindings, elements, valuerefs
from .fileinfo import NO_END

ERROR, WARNING, INFO = "error", "warning", "info"
KINDS = (b"PHXWI", b"PHXSC")  # a widget file, a scene: the files that hold instances, bindings and animations
# a track type -> the value type of the property it animates (``fields.SBuiltin.vtype``)
TRACK_VALUES = {"e613cfd0": "float", "7563a113": "vec3", "ab390ed2": "color", "7ab8a12e": "bool"}
OTHER_FILE_MODES = (3, 4)  # DataMode WidgetItem and DataItem: made from the list's item file (phoenix-scene-format.md)
COMPONENT_RANGE = 7  # the top nibble of a component's or effect's UniqueId (0x7xxxxxxx; built-ins are 0x8, custom 0x1)
USE_COUNT = "use_count"  # the one finding whose text is a count's (trn, so not in TEXTS)
MOVING = ("n", "index", "count", "stored", "found", "used")  # an issue's fields that name a place, not a thing
SINGLE_AXIS = (2, 3, 4, 5)  # a track on one coordinate (``PropertyField``) is a float whatever the property is


TEXTS = {
    "data_object": N_("ui.check_data_object"),
    "container_data": N_("ui.check_container_data"),
    "binding_end": N_("ui.check_binding_end"),
    "binding_path": N_("ui.check_binding_path"),
    "track_end": N_("ui.check_track_end"),
    "track_instance": N_("ui.check_track_instance"),
    "track_property": N_("ui.check_track_property"),
    "orphan_group": N_("ui.check_orphan_group"),
    "end_component": N_("ui.check_end_component"),
    "value_component": N_("ui.check_value_component"),
    "value_missing": N_("ui.check_value_missing"),
    "group_template": N_("ui.check_group_template"),
    "group_shared": N_("ui.check_group_shared"),
    "name_repeated": N_("ui.check_name_repeated"),
    "guid_repeated": N_("ui.check_guid_repeated"),
    "uid_repeated": N_("ui.check_uid_repeated"),
    "unreadable": N_("ui.check_unreadable"),
    # the findings of ``crossrefs`` (the files a file places, its widget types and the built-ins)
    "self_component": N_("ui.check_self_component"),
    "end_property": N_("ui.check_end_property"),
    "end_placed_component": N_("ui.check_end_placed_component"),
    "end_builtin": N_("ui.check_end_builtin"),
    "default_type": N_("ui.check_default_type"),
    "end_types": N_("ui.check_end_types"),
}


@dataclass(frozen=True)
class SIssue:
    """One finding: ``level``, a ``code`` (a key of ``TEXTS``), and the fields its text takes."""

    level: str
    code: str
    params: tuple[tuple[str, object], ...] = ()

    def text(self) -> str:
        """The finding in the interface's language."""
        params: dict[str, Any] = dict(self.params)
        if self.code == USE_COUNT:
            return trn("ui.check_use_count", int(params.pop("n")), **params)
        return tr(TEXTS[self.code], **params)

    def english(self) -> str:
        """The finding in English (what the lint prints)."""
        return english("ui.check_use_count" if self.code == USE_COUNT else TEXTS[self.code], **dict(self.params))


def _issue(level: str, code: str, **params: object) -> SIssue:
    return SIssue(level, code, tuple(params.items()))


def errors(issues: list[SIssue]) -> list[SIssue]:
    return [issue for issue in issues if issue.level == ERROR]


def held_by_guid(root: dict) -> dict[str, dict]:
    """Every object the file holds that has a GUID (instances at any depth, group templates, animations), by GUID."""
    return {str(uuid.UUID(bytes_le=node["guid"])): node for node in phoenixedit.walk(root) if node.get("guid")}


def _lost(steps: list[tuple[int, str | None]], held: dict[str, dict]) -> set[str]:
    """The GUID a path names that the file does not hold. A path goes on inside the widget file a container places
    or a list makes its items from (children, animations), which is another file's: the check ends there."""
    for mode, guid in steps:
        if mode in OTHER_FILE_MODES:
            return set()
        if not guid:
            continue
        node = held.get(guid)
        if node is None:
            return {guid}
        if elements.kind_of(node) == "container" and phoenixfields.get(node, "Template"):
            return set()
    return set()


def _data_objects(root: dict, held: dict[str, dict], used: set[int]) -> tuple[list[SIssue], dict[int, set[str]]]:
    """The data objects naming an instance the file does not hold; and, per such object, the GUIDs it misses."""
    out, missing = [], {}
    for i, dobj in enumerate(bindings.objects(root, bindings.DATA_OBJECTS)):
        lost = _lost(bindings._steps(dobj), held)
        if lost:
            missing[i] = lost
            out.append(_issue(ERROR, "data_object", n=i, guid=", ".join(sorted(lost)), used=i in used))
    return out, missing


def _containers(root: dict, n_data: int) -> tuple[list[SIssue], set[int]]:
    out, used = [], set()
    for i, pc in enumerate(bindings.objects(root, bindings.CONTAINERS)):
        index = int(phoenixfields.get(pc, bindings.DATA_INDEX, 0) or 0)
        used.add(index)
        if index >= n_data:
            out.append(_issue(ERROR, "container_data", n=i, index=index, count=n_data))
    return out, used


def _ends_of(root: dict) -> tuple[int, int]:
    """The number of path containers and of all ends (the one index space of bindings and tracks)."""
    n_path = len(bindings.objects(root, bindings.CONTAINERS))
    return n_path, n_path + len(bindings.objects(root, bindings.OWN)) + len(bindings.objects(root, bindings.CONSTANTS))


def _bindings(root: dict, missing: dict[int, set[str]]) -> list[SIssue]:
    out = []
    pcs = bindings.objects(root, bindings.CONTAINERS)
    _n_path, total = _ends_of(root)
    for n, binding in enumerate(bindings.objects(root, bindings.BINDINGS)):
        lost: set[str] = set()
        for key in (bindings.SOURCES, bindings.TARGETS):
            for end in phoenixfields.get(binding, key, []) or []:
                if end == NO_END:
                    continue
                if end >= total:
                    out.append(_issue(ERROR, "binding_end", n=n, index=end, count=total))
                elif end < len(pcs):
                    lost |= missing.get(int(phoenixfields.get(pcs[end], bindings.DATA_INDEX, 0) or 0), set())
        if lost:
            out.append(_issue(ERROR, "binding_path", n=n, guid=", ".join(sorted(lost))))
    return out


def _track_value(root: dict, pc: dict) -> str | None:
    """The value type of the built-in property a path container ends on (None: not a built-in, not known)."""
    steps = list(phoenixedit.objects(pc, "PropertyPath"))
    if not steps:
        return None
    last = steps[-1]
    builtin = phoenixfields.BUILTIN_BY_ID.get(int(phoenixfields.get(last, "UniqueId", 0) or 0))
    if builtin is None or builtin.vtype == "value":  # no type known: the table lacks it, as it lacked a shipped bool
        return None
    if int(phoenixfields.get(last, "PropertyField", 1) or 1) in SINGLE_AXIS:
        return "float"
    return builtin.vtype


def _tracks(root: dict, missing: dict[int, set[str]]) -> list[SIssue]:
    out = []
    pcs = bindings.objects(root, bindings.CONTAINERS)
    n_path, total = _ends_of(root)
    n_own = total - n_path - len(bindings.objects(root, bindings.CONSTANTS))
    for animation in phoenixedit.objects(root, "AnimationInstances"):
        name = phoenixedit.object_name(animation) or ""
        for track in phoenixedit.objects(animation, "Tracks"):
            index = int(phoenixfields.get(track, bindings.TRACK_INDEX, 0) or 0)
            if index >= n_path + n_own:
                out.append(_issue(ERROR, "track_end", animation=name, index=index, count=n_path + n_own))
                continue
            if index >= n_path:
                continue  # one of the widget's own custom properties: its type is the property's, not read here
            pc = pcs[index]
            lost = missing.get(int(phoenixfields.get(pc, bindings.DATA_INDEX, 0) or 0))
            if lost:
                out.append(_issue(ERROR, "track_instance", animation=name, index=index, guid=", ".join(sorted(lost))))
            value, wanted = _track_value(root, pc), TRACK_VALUES.get(f"{track['type']:08x}")
            if value is not None and wanted is not None and value != wanted:
                out.append(_issue(ERROR, "track_property", animation=name, index=index, wanted=wanted, found=value))
    return out


def _uses(root: dict) -> list[SIssue]:
    """Each path or own container's ``UseCount`` against the bindings and tracks that name it (what the editor keeps;
    a track left on the old index after the ends moved shows here)."""
    counted: dict[int, int] = {}
    for binding in bindings.objects(root, bindings.BINDINGS):
        for key in (bindings.SOURCES, bindings.TARGETS):
            for end in phoenixfields.get(binding, key, []) or []:
                counted[end] = counted.get(end, 0) + 1
    for track in bindings.track_nodes(root):
        index = int(phoenixfields.get(track, bindings.TRACK_INDEX, 0) or 0)
        counted[index] = counted.get(index, 0) + 1
    ends = [*bindings.objects(root, bindings.CONTAINERS), *bindings.objects(root, bindings.OWN)]
    return [
        _issue(ERROR, USE_COUNT, index=i, stored=int(phoenixfields.get(end, "UseCount")), n=counted.get(i, 0))
        for i, end in enumerate(ends)
        if phoenixedit.get_entry(end, "UseCount") is not None
        and int(phoenixfields.get(end, "UseCount")) != counted.get(i, 0)
    ]


def _orphans(root: dict) -> list[SIssue]:
    shown = {element.template for element in elements.tree(root).walk() if element.kind == "group"}
    return [_issue(INFO, "orphan_group", guid=guid) for guid in elements.groups_of(root) if guid not in shown]


def is_plain(node: dict) -> bool:
    """An instance that places nothing (no file, no group template): the components and effects a path or a value
    names by UniqueId are its own; a placing instance's paths and values go on into what it places."""
    kind = elements.kind_of(node)
    if kind == "container":
        return not phoenixfields.get(node, "Template")
    return kind in elements.KINDS.values() and not (kind == "group" and phoenixfields.get(node, "GroupTemplate"))


def unique_ids(node: dict) -> list[int]:
    """The UniqueIds of an instance's components and effects."""
    return [
        int(phoenixfields.get(item, "UniqueId", 0) or 0)
        for name in ("Components", "Effects")
        for item in phoenixedit.objects(node, name)
    ]


def is_component_id(unique_id: int) -> bool:
    return unique_id >> 28 == COMPONENT_RANGE


def _end_components(root: dict, held: dict[str, dict]) -> list[SIssue]:
    """The path ends that name a component or effect UniqueId the instance they sit on does not have."""
    out = []
    objs = bindings.objects(root, bindings.DATA_OBJECTS)
    for i, pc in enumerate(bindings.objects(root, bindings.CONTAINERS)):
        index = int(phoenixfields.get(pc, bindings.DATA_INDEX, 0) or 0)
        steps = bindings._steps(objs[index]) if index < len(objs) else []
        ids = [int(phoenixfields.get(step, "UniqueId", 0) or 0) for step in phoenixedit.objects(pc, "PropertyPath")]
        if not ids or not is_component_id(ids[0]) or any(mode in OTHER_FILE_MODES for mode, _ in steps):
            continue
        node = held.get(steps[-1][1] or "") if steps else None
        if node is not None and is_plain(node) and ids[0] not in unique_ids(node):
            out.append(_issue(ERROR, "end_component", n=i, uid=f"{ids[0]:08x}", guid=steps[-1][1]))
    return out


def _values(root: dict, held: dict[str, dict], was: set[str] | frozenset[str]) -> list[SIssue]:
    """The property values that name a component or effect their instance lacks, or an instance the file does not hold
    (one it held when opened, or a component's value naming a GUID that no object of the file has)."""
    out = []
    for owner, value in valuerefs.values_of(root):
        ids = [int(i) for i in phoenixfields.get(value, "PropertyIdPath") or []]
        guid, plain = valuerefs.named(value), is_plain(owner)
        by_component = bool(ids) and is_component_id(ids[0])
        if plain and by_component and ids[0] not in unique_ids(owner):
            out.append(_issue(ERROR, "value_component", uid=f"{ids[0]:08x}", owner=valuerefs.guid_text(owner) or ""))
        elif guid and guid not in held and (guid in was or (plain and by_component)):
            out.append(_issue(ERROR, "value_missing", guid=guid, owner=valuerefs.guid_text(owner) or ""))
    return out


def _groups(root: dict) -> list[SIssue]:
    """A group instance whose template the file lacks, and two that show the same template (each instance has its own
    in every shipped file: ``groupcopy.renew``)."""
    templates = elements.groups_of(root)
    shown: dict[str, int] = {}
    for node in phoenixedit.walk(root):
        if elements.kind_of(node) == "group" and phoenixfields.get(node, "GroupTemplate"):
            template = str(phoenixfields.get(node, "GroupTemplate"))
            shown[template] = shown.get(template, 0) + 1
    return [
        *(_issue(ERROR, "group_template", guid=template) for template in shown if template not in templates),
        *(_issue(ERROR, "group_shared", guid=template, n=n) for template, n in shown.items() if n > 1),
    ]


def _identity(root: dict) -> list[SIssue]:
    """Repeated GUIDs, repeated UniqueIds on one instance, and repeated names (``NameCrc``) among the instances."""
    out: list[SIssue] = []
    count: dict[str, int] = {}
    for node in phoenixedit.walk(root):
        guid = valuerefs.guid_text(node)
        if guid:
            count[guid] = count.get(guid, 0) + 1
        ids = unique_ids(node)
        out += [
            _issue(ERROR, "uid_repeated", uid=f"{i:08x}", owner=guid or "")
            for i in sorted(set(ids))
            if ids.count(i) > 1
        ]
    out += [_issue(ERROR, "guid_repeated", guid=guid, n=n) for guid, n in count.items() if n > 1]
    names: dict[int, list[str]] = {}
    for element in elements.tree(root).walk():
        crc = int(phoenixfields.get(element.node, "NameCrc", 0) or 0) if element.kind != "template" else 0
        if crc:
            names.setdefault(crc, []).append(phoenixedit.object_name(element.node) or "")
    return [
        *out,
        *(_issue(ERROR, "name_repeated", name=found[0], n=len(found)) for found in names.values() if len(found) > 1),
    ]


def check(root: dict, was: set[str] | frozenset[str] = frozenset()) -> list[SIssue]:
    """Every issue of a widget file's or a scene's root: errors first, then infos. ``was`` are the GUIDs the file held
    before the edits: a value naming one that is gone is an error whatever its path."""
    held = held_by_guid(root)
    found, path_used = _containers(root, len(bindings.objects(root, bindings.DATA_OBJECTS)))
    data, missing = _data_objects(root, held, path_used)
    issues = [*data, *found, *_bindings(root, missing), *_tracks(root, missing), *_uses(root)]
    issues += [*_end_components(root, held), *_values(root, held, was), *_groups(root), *_identity(root)]
    return [*issues, *_orphans(root)]


def _identity_of(issue: SIssue) -> tuple:
    """What an issue is about, without the places that move when an edit shifts indices (a use count of end 5 that
    is end 4 after an end went is the same finding)."""
    return (issue.code, *(value for name, value in issue.params if name not in MOVING))


def introduced(now: list[SIssue], before: list[SIssue]) -> list[SIssue]:
    """The errors of ``now`` that ``before`` (the issues when the file was opened) did not have: what an edit added.
    Each of ``before`` covers one of ``now``, so a second one of the same kind is new."""
    pending = Counter(_identity_of(issue) for issue in errors(before))
    out = []
    for issue in errors(now):
        key = _identity_of(issue)
        if pending[key] > 0:
            pending[key] -= 1
        else:
            out.append(issue)
    return out


def is_checked(data: bytes) -> bool:
    """Whether ``data`` is a widget file or a scene (the files this checks)."""
    return data[:5] in KINDS


def check_bytes(data: bytes, schema: dict | None = None) -> list[SIssue]:
    """The issues of a file's bytes; a file of another kind has none, one that does not decode has an error."""
    if not is_checked(data):
        return []
    try:
        return check(phoenixread.load(data, schema or phoenix.load_schema()).m_root)
    except (ValueError, EOFError, KeyError, struct.error) as exc:
        return [_issue(ERROR, "unreadable", error=str(exc))]
