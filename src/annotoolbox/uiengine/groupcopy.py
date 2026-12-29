"""Copying a group instance: its group template goes with it, with fresh GUIDs (a copy never shares a template).

``templates_of(root, node)`` holds the templates the group instances under ``node`` show (and the ones they nest),
``renew(doc, node, groups)`` gives every such instance a copy of its template and returns the copies, which the
caller puts into the file's ``Groups`` (``uidoc.CUiDoc.add_instance``). docs/apps/ui-editor.md, "Names and ids".
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from ..formats import phoenix, phoenixedit, phoenixfields
from . import elements

GROUP_INSTANCE, GROUP_TEMPLATE = "fa702d0c", "2f208351"  # the type hashes of a group instance and a group template


@dataclass
class SClip:
    """What Copy holds: an element's object as it was, the decoder of the file it came from, its name and the group
    templates its group instances show (by GUID, as they were)."""

    node: dict
    decoder: object
    name: str
    kind: str
    groups: dict[str, dict]


def _text(guid: bytes) -> str:
    return str(uuid.UUID(bytes_le=guid))


def _group_instances(node: dict) -> list[dict]:
    return [item for item in phoenixedit.walk(node) if item["schema_type"] == GROUP_INSTANCE]


def templates_of(root: dict, node: dict) -> dict[str, dict]:
    """The group templates the group instances under ``node`` show, with the ones those nest, by GUID (the nodes of
    ``root`` itself)."""
    groups = elements.groups_of(root)
    found: dict[str, dict] = {}
    todo = _group_instances(node)
    while todo:
        reference = phoenixfields.get(todo.pop(), "GroupTemplate")
        if reference in groups and reference not in found:
            found[reference] = groups[reference]
            todo += _group_instances(groups[reference])
    return found


def held(root: dict, node: dict) -> dict[str, dict]:
    """``templates_of`` as copies that stay as they are while the file goes on changing (what Copy holds)."""
    return {
        guid: phoenixedit.clone_object(template, is_fresh=False) for guid, template in templates_of(root, node).items()
    }


def _renewed(doc, source: dict) -> tuple[dict, dict[str, str]]:
    """A copy of one group template with new GUIDs on it and on the group templates it nests, and the map from the
    old GUIDs to the new ones (a template the file stores without the inline flag keeps its GUID through a clone)."""
    copy = doc.clone_fresh(source, "group")
    renamed: dict[str, str] = {}
    for old, new in zip(phoenixedit.walk(source), phoenixedit.walk(copy), strict=True):
        if old["schema_type"] != GROUP_TEMPLATE or not old.get("guid"):
            continue
        if new["guid"] == old["guid"]:
            new["guid"] = doc.fresh_guid("group")
        renamed[_text(old["guid"])] = _text(new["guid"])
    for instance in _group_instances(copy):
        reference = phoenixfields.get(instance, "GroupTemplate")
        if reference in renamed:
            phoenixedit.set_raw(instance, "GroupTemplate", phoenix.ref_bytes(GROUP_TEMPLATE, renamed[reference]))
    return copy, renamed


def renew(doc, node: dict, groups: dict[str, dict]) -> list[dict]:
    """Point every group instance under ``node`` at a copy of its template taken from ``groups`` (by GUID); returns
    the copies. An instance whose template ``groups`` lacks stays as it is."""
    made = []
    for instance in _group_instances(node):
        reference = phoenixfields.get(instance, "GroupTemplate")
        if reference not in groups:
            continue
        template, renamed = _renewed(doc, groups[reference])
        phoenixedit.set_raw(instance, "GroupTemplate", phoenix.ref_bytes(GROUP_TEMPLATE, renamed[reference]))
        made.append(template)
    return made
