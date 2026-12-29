"""One widget file's binding tables in a form the rules and the flow can walk.

``CFileInfo`` reads the property, custom and constant ends of a Phoenix file's bindings (the ends are one index
space, docs/formats/phoenix-scene-format.md "Binding ends"); ``varint_list`` reads a stored list of ends.
"""

from __future__ import annotations

import struct

from ..formats import leb128, phoenixedit

FIELD_SELF = 1  # PropertyField: the whole value (2 to 5: the x, y, z and w of a vector)
SELF = "self"
INST = "inst"
NO_END = 0xFFFFFFFF  # a binding's end index that names no end (the shipped files hold it; the game skips it)
BUILTIN_FIRST = 0x80000000  # a widget's built-in properties have UniqueIds from here on


def varint_list(raw: bytes) -> list[int]:
    """A 0x801 list (LEB128 count, u32 each)."""
    count, used = leb128.decode(raw)
    return [struct.unpack_from("<I", raw, used + 4 * i)[0] for i in range(count)]


def u32(node: dict, field: str) -> int | None:
    entry = phoenixedit.get_entry(node, field)
    return (
        struct.unpack("<I", entry["raw"][:4])[0]
        if entry is not None and "raw" in entry and len(entry["raw"]) >= 4
        else None
    )


def field_of(node: dict) -> int:
    """The ``PropertyField`` of a path step or a custom container: 1 (the whole value) where the file states none, 2 to 5
    the x, y, z and w of a vector."""
    value = u32(node, "PropertyField")
    return FIELD_SELF if value is None else value


def _neededu32(node: dict, field: str) -> int:
    """``_u32`` of a field a binding table cannot do without; ``KeyError`` when it is not there."""
    value = u32(node, field)
    if value is None:
        raise KeyError(f"a binding table object without {field}")
    return value


type DataPath = list[tuple[int | None, bytes | None]]  # per step: its DataMode and the instance it names


class CFileInfo:
    """The binding tables of one widget file in a form the flow can walk."""

    def __init__(self, root: dict) -> None:
        self.m_root = root
        self.m_props = phoenixedit.objects(root, "18b0dff0")
        self.m_classes = {  # a game object property's class: the template reference it carries
            uid: phoenixedit.raw_of(property_node, "ObjectTemplate")
            for property_node in self.m_props
            if (uid := u32(property_node, "UniqueId")) is not None
            and u32(property_node, "PropertyType") == 19
            and phoenixedit.get_entry(property_node, "ObjectTemplate") is not None
        }
        self.m_instances = {
            node["guid"]: node for node in phoenixedit.walk(root) if node.get("guid") and node.get("flags") == 2
        }
        self.m_data_paths: list[DataPath] = []
        for dobj in phoenixedit.objects(root, "8fda299c"):
            path: DataPath = []
            for item in phoenixedit.objects(dobj, "15a30137"):
                entry = phoenixedit.get_entry(item, "b25f63de")
                path.append(
                    (
                        u32(item, "DataMode"),
                        entry["raw"][5:21] if entry is not None and len(entry["raw"]) >= 21 else None,
                    )
                )
            self.m_data_paths.append(path)
        self.m_property_containers = [
            (
                _neededu32(container, "a86f2815"),
                [
                    _neededu32(property_node, "UniqueId")
                    for property_node in phoenixedit.objects(container, "PropertyPath")
                ],
            )
            for container in phoenixedit.objects(root, "PropertyContainers")
        ]
        self.m_custom_containers = [
            _neededu32(custom_container, "CustomPropertyIndex")
            for custom_container in phoenixedit.objects(root, "7ff8905c")
        ]
        self.m_property_fields = [  # per property container: the PropertyField of each step of its path
            [field_of(step) for step in phoenixedit.objects(container, "PropertyPath")]
            for container in phoenixedit.objects(root, "PropertyContainers")
        ]
        self.m_custom_fields = [field_of(node) for node in phoenixedit.objects(root, "7ff8905c")]
        self.m_bindings = [
            (
                varint_list(phoenixedit.raw_of(binding, "28c38074")),
                varint_list(phoenixedit.raw_of(binding, "cec4084b")),
                phoenixedit.objects(binding, "ConverterInstance")[0]["type"]
                if phoenixedit.objects(binding, "ConverterInstance")
                else 0,
            )
            for binding in phoenixedit.objects(root, "a4336119")
        ]

    def end(self, i: int) -> tuple[DataPath, list[int]] | None:
        """A binding end as (data object path, property ids); None for a constant. The ends are one index space: the
        property containers, the custom property containers, then the constants (phoenix-scene-format "Binding ends")."""
        container_count = len(self.m_property_containers)
        if i < container_count:
            data_path_index, property_ids = self.m_property_containers[i]
            return self.m_data_paths[data_path_index], property_ids
        if i < container_count + len(self.m_custom_containers):
            return [(1, None)], [_neededu32(self.m_props[self.m_custom_containers[i - container_count]], "UniqueId")]
        return None

    def fields(self, i: int) -> list[int] | None:
        """The ``PropertyField`` (the axis) of each step of the end ``i``, in the order of ``end``'s ids; None for a
        constant."""
        container_count = len(self.m_property_containers)
        if i < container_count:
            return self.m_property_fields[i]
        if i < container_count + len(self.m_custom_containers):
            return [self.m_custom_fields[i - container_count]]
        return None

    @staticmethod
    def target_of(data_path: DataPath) -> tuple[str, bytes | None] | None:
        """The widget a data object path names: the file itself or an instance (below groups)."""
        if len(data_path) == 1 and data_path[0][0] == 1:
            return SELF, None
        if data_path and data_path[-1][0] == 0:
            return INST, data_path[-1][1]
        return None


def component_ids(root: dict) -> set[int]:
    """The UniqueIds of the components the file's root has."""
    return {u32(node, "UniqueId") or 0 for node in phoenixedit.objects(root, "Components")}


def property_ids(root: dict) -> set[int]:
    """The UniqueIds of the custom properties the file's root declares."""
    return {u32(node, "UniqueId") or 0 for node in phoenixedit.objects(root, "RuntimeCustomProperties")}
