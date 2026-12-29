"""The property values of a template that name another object: an instance (a GUID value, as an infotip's button) or
a component or effect of their own instance (a path that starts with its UniqueId).

The edits that take an instance, a component or an effect out use ``naming`` and ``of_component`` to find what they
would leave pointing at nothing, and ``drop`` to remove it (the caller records the owners for undo); a paste uses
``foreign``. ``named`` reads one value. docs/formats/phoenix-scene-format.md, "Property values".
"""

from __future__ import annotations

import uuid

from ..formats import phoenixedit, phoenixfields

ID_VALUE = 0x1900  # a typed value that holds a GUID
NULL = "00000000-0000-0000-0000-000000000000"


def guid_text(node: dict) -> str | None:
    """The GUID of an instance or another object that has one."""
    return str(uuid.UUID(bytes_le=node["guid"])) if node.get("guid") else None


def held(root: dict) -> set[str]:
    """The GUID of every object of the template that has one (instances at any depth, group templates, animations)."""
    return {guid for node in phoenixedit.walk(root) if (guid := guid_text(node))}


def named(value_node: dict) -> str | None:
    """The GUID a property value holds (None: it holds another kind of value, or the null GUID)."""
    value = phoenixfields.get(value_node, "Value")
    if isinstance(value, tuple) and len(value) == 2 and value[0] == ID_VALUE and isinstance(value[1], str):
        return None if value[1] == NULL else value[1]
    return None


def values_of(root: dict) -> list[tuple[dict, dict]]:
    """Every (owner, property value) of the template: the owners are the instances, at any depth."""
    return [
        (owner, value) for owner in phoenixedit.walk(root) for value in phoenixedit.objects(owner, "PropertyValues")
    ]


def naming(root: dict, guids: set[str], removed: list[dict]) -> list[tuple[dict, dict]]:
    """The values that name one of ``guids``, of owners outside the subtrees ``removed`` (the instances that go
    themselves: what they hold goes with them)."""
    found, stack = [], [root]
    while stack:
        node = stack.pop()
        if any(node is gone for gone in removed):
            continue
        found += [(node, value) for value in phoenixedit.objects(node, "PropertyValues") if named(value) in guids]
        stack += [child for entry in node["fields"] for child in entry["objs"]]
    return found


def of_component(node: dict, unique_id: int) -> list[tuple[dict, dict]]:
    """The values ``node`` holds whose path starts with the UniqueId of one of its components or effects."""
    return [
        (node, value)
        for value in phoenixedit.objects(node, "PropertyValues")
        if (phoenixfields.get(value, "PropertyIdPath") or [None])[0] == unique_id
    ]


def owners(pairs: list[tuple[dict, dict]]) -> list[dict]:
    """The distinct owners of ``pairs`` (what an undo step must record)."""
    out: list[dict] = []
    for owner, _value in pairs:
        if not any(owner is seen for seen in out):
            out.append(owner)
    return out


def drop(pairs: list[tuple[dict, dict]]) -> None:
    """Take the values of ``pairs`` off their owners."""
    for owner in owners(pairs):
        gone = [value for holder, value in pairs if holder is owner]
        kept = [value for value in phoenixedit.objects(owner, "PropertyValues") if not any(value is g for g in gone)]
        phoenixedit.set_objects(owner, "PropertyValues", kept)


def foreign(nodes: list[dict], known: set[str], held: set[str]) -> list[tuple[dict, dict]]:
    """The values inside ``nodes`` (copies about to be put into a file) that name an instance of the file they were
    copied from (``known``) which neither the target file (``held``) nor the copies themselves hold."""
    own = {guid for node in nodes for sub in phoenixedit.walk(node) if (guid := guid_text(sub))}
    return [
        (owner, value)
        for node in nodes
        for owner, value in values_of(node)
        if (guid := named(value)) in known and guid not in held and guid not in own
    ]
