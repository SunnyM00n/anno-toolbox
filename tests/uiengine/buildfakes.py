"""Synthetic Phoenix files of the build-rule tests: a label file with typed properties, an enum file, a world list."""

from __future__ import annotations

from tests.ui.hud.worldfakes import ITEM_CLASS
from tests.ui.uifakes import SCHEMA, UI_VERSIONS, instance, widget

from annotoolbox.formats import phoenixedit, phoenixread, phoenixwrite
from annotoolbox.uiengine.fileinfo import CFileInfo

X = 2  # PropertyField: the x of a vector
POSITION, SIZE = phoenixedit.BUILTIN["Position"], phoenixedit.BUILTIN["Size"]
A, B = "aaaaaaaa-0000-0000-0000-000000000001", "bbbbbbbb-0000-0000-0000-000000000002"
DIVIDE = "b52f3dd9"
GUID = "cccccccc-0000-0000-0000-000000000003"


def width_onto_position(field: int):
    return lambda wf, node: wf.bind(wf.own("Width"), wf.end(node, [POSITION], field=field))


def file_of(guid: str, build) -> bytes:
    root, wf = widget(guid)
    node = wf.add_instance(instance("41a404e5", "Label"))
    for name, kind in (("Width", "float"), ("Count", "int"), ("Pair", "vec2"), ("Out", "float")):
        wf.add_property(name, kind)
    build(wf, node)
    wf.finish(guid)
    return phoenixwrite.write_file(SCHEMA, "WI", root, UI_VERSIONS)


def info_of(data: bytes) -> CFileInfo:
    return CFileInfo(phoenixread.load(data, SCHEMA).m_root)


ENUM_A, ENUM_B = bytes(range(1, 17)), bytes(range(17, 33))


def enum_file(constant_asset: bytes | None, property_asset: bytes = ENUM_A) -> bytes:
    """A file with an enum property and an Equal against an enum constant (None: a constant without its asset)."""
    root, wf = widget(A)
    wf.add_property("Speed", "enum")
    wf.add_property("Shown", "bool")
    end = wf.constant("enum", 2, constant_asset or ENUM_A)
    if constant_asset is None:  # the fault: an enum constant that names no asset
        phoenixedit.set_raw(wf.m_constants[0], "EnumAssetId", bytes(16))
    wf.bind([wf.own("Speed"), end], wf.own("Shown"), "9bd3b2dc")
    wf.finish(A)
    # an own enum property names its enum asset by a reference (5 bytes, then the GUID)
    (prop,) = [p for p in phoenixedit.objects(root, "18b0dff0") if phoenixedit.object_name(p) == "Speed"]
    phoenixedit.set_raw(prop, "EnumAsset", b"\x01\x00\x00\x00\x00" + property_asset)
    return phoenixwrite.write_file(SCHEMA, "WI", root, UI_VERSIONS)


