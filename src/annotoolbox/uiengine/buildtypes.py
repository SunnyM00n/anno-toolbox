"""Rules 18 and 19 of the build rules: the types a binding joins and the enum a constant names (B1, B2, B4).

``type_lines(info)`` holds each plain assignment and each division against the types of its ends, ``text_lines(info)``
a text of the scene's data against a whole number, ``enum_lines(info)`` each enum constant against its enum asset.
They read the file and the schema only and return text lines; ``buildrules`` turns them into findings. The cause:
a float written onto a whole vector fails the scene's build with no message.
"""

from __future__ import annotations

from ..formats import phoenixedit, phoenixfields
from .datakinds import SELF_PATH, data_kind
from .fileinfo import CFileInfo

ASSIGN, DIVIDE = int(phoenixedit.ASSIGN, 16), int("b52f3dd9", 16)
AXES = (2, 3, 4, 5)  # PropertyField: the x, y, z and w of a vector
OWN_TYPES = {0: "bool", 1: "int", 2: "u32", 3: "float", 4: "string", 5: "vec2", 6: "vec3", 18: "color"}
NUMBERS = ("int", "u32", "float")  # what Divide takes as its second input after a float
VECTORS = ("vec2", "vec3")


def _own_type(info: CFileInfo, uid: int) -> str | None:
    node = next((p for p in info.m_props if phoenixedit.u32_of(p, "UniqueId") == uid), None)
    return None if node is None else OWN_TYPES.get(phoenixedit.u32_of(node, "PropertyType"))


def _narrow(kind: str | None, axis: int) -> str | None:
    """The type a vector gives through the axis ``axis``: a float for a coordinate, itself for the whole."""
    if kind is None or axis not in AXES:
        return kind
    return "float" if kind in VECTORS else None


def _end_type(info: CFileInfo, index: int) -> str | None:
    """The type of the value a binding end carries; None where the file alone does not say (a property of another
    file, a path below a game object, an event): the check then judges nothing."""
    pcs, customs = len(info.m_property_containers), len(info.m_custom_containers)
    axis = info.fields(index)
    end = info.end(index)
    if end is None:
        constants = phoenixedit.objects(info.m_root, "8e4aa971")
        at = index - pcs - customs
        return OWN_TYPES.get(phoenixedit.u32_of(constants[at], "PropertyType")) if 0 <= at < len(constants) else None
    path, ids = end
    if axis is None or len(ids) != 1:
        return None
    if index >= pcs or path == SELF_PATH:
        return _narrow(_own_type(info, ids[0]), axis[0])
    builtin = phoenixfields.BUILTIN_BY_ID.get(ids[0])
    return _narrow(builtin.vtype if builtin and builtin.vtype in OWN_TYPES.values() else None, axis[0])


def _is_number_and_vector(first: str | None, second: str | None) -> bool:
    return (first in NUMBERS and second in VECTORS) or (first in VECTORS and second in NUMBERS)


CONSTANTS = "8e4aa971"  # a file's list of constant ends
ENUM_KIND = phoenixedit.PROPERTY_TYPES["enum"]


def _constant_asset(node: dict) -> bytes:
    return bytes(phoenixedit.raw_of(node, "EnumAssetId")) if phoenixedit.has_field(node, "EnumAssetId") else bytes(16)


def _own_enum_asset(info: CFileInfo, index: int) -> bytes | None:
    """The enum asset an own property of the file that is an enum names (its ``EnumAsset`` reference's GUID; empty
    where it names none); None where the end is not an enum property of the file."""
    try:
        end = info.end(index)
    except IndexError:  # an index the file lacks: rule 4 names it
        return None
    if end is None or end[0] != SELF_PATH or len(end[1]) != 1:
        return None
    node = next((p for p in info.m_props if phoenixedit.u32_of(p, "UniqueId") == end[1][0]), None)
    if node is None or phoenixedit.u32_of(node, "PropertyType") != ENUM_KIND:
        return None
    raw = bytes(phoenixedit.raw_of(node, "EnumAsset")) if phoenixedit.has_field(node, "EnumAsset") else b""
    return raw[5:21] if len(raw) == 21 else b""


def _joined_enums(info: CFileInfo, constants: list[dict]) -> dict[int, set[bytes]]:
    """For each constant the enum assets of the own enum properties it is bound together with as a source."""
    first = len(info.m_property_containers) + len(info.m_custom_containers)
    found: dict[int, set[bytes]] = {}
    for sources, _targets, _converter in info.m_bindings:
        enums = {asset for i in sources if (asset := _own_enum_asset(info, i)) is not None and asset}
        for index in sources:
            if 0 <= index - first < len(constants) and enums:
                found.setdefault(index - first, set()).update(enums)
    return found


def enum_rows(info: CFileInfo) -> list[tuple[str, int, bytes | None]]:
    """The findings of ``enum_lines`` as (line, constant number, the asset that would fix it or None): the one enum
    asset of the property the constant is bound together with, where there is exactly one."""
    constants = phoenixedit.objects(info.m_root, CONSTANTS)
    joined = _joined_enums(info, constants)
    out: list[tuple[str, int, bytes | None]] = []
    for number, node in enumerate(constants):
        if phoenixedit.u32_of(node, "PropertyType") == ENUM_KIND and not any(_constant_asset(node)):
            assets = joined.get(number, set())
            out.append(
                (
                    f"constant {number} is an enum and names no enum asset",
                    number,
                    next(iter(assets)) if len(assets) == 1 else None,
                )
            )
    first = len(info.m_property_containers) + len(info.m_custom_containers)
    for number, (sources, _targets, _converter) in enumerate(info.m_bindings):
        enums = [asset for i in sources if (asset := _own_enum_asset(info, i)) is not None and asset]
        for index in sources:
            if 0 <= index - first < len(constants) and enums:
                asset = _constant_asset(constants[index - first])
                if any(asset) and asset not in enums:  # a constant with none is named above
                    line = f"binding {number} joins an enum property with a constant of another enum asset"
                    out.append((line, index - first, enums[0] if len(set(enums)) == 1 else None))
    return out


def enum_lines(info: CFileInfo) -> list[str]:
    """Rule 19, enum constants name their enum: a constant of the enum type carries a non-zero ``EnumAssetId`` (all 549
    in 117's files do), and one joined with an own property that is an enum carries that property's asset. The engine
    builds a constant from its value and that id alone: with none it is a plain unsigned number, and an enum compared
    with it fails the scene's build (an Equal of the game speed against a constant, load state 6, -200)."""
    return [line for line, _number, _asset in enum_rows(info)]


WHOLE_NUMBERS = ("int", "u32", "bool")  # 117's files assign a text onto a float 12 times, never onto these


def text_lines(info: CFileInfo) -> list[str]:
    """Rule 18, the text of the scene's data: a plain assignment of a field that the game's class tables type as a
    string onto an int, an unsigned int or a bool is a wrong-type copy, which fails the scene's build (the player count
    onto a depth, load state 6, -8). It runs in every file, as a widget file holds the bindings of a page; 117's 4,830
    files hold none (12 onto a float, which stay unjudged)."""
    out = []
    for number, (sources, targets, operator) in enumerate(info.m_bindings):
        if operator == ASSIGN and len(sources) == 1 and len(targets) == 1 and data_kind(info, sources[0]) == "string":
            target = _end_type(info, targets[0])
            if target in WHOLE_NUMBERS:
                out.append(
                    f"binding {number} assigns a text of the scene's data onto {'an' if target == 'int' else 'a'} {target}"
                )
    return out


def type_lines(info: CFileInfo) -> list[str]:
    """Rule 18, types fit: a plain assignment of a number onto a vector or of a vector onto a number, and a division
    whose first input is a float and whose second is not a number. The engine's value copy refuses a float onto a whole
    vector; 117's own plain assignments (4,830 files, measured) never join a number and a vector, while they do join a
    vec3 and a vec2 and an int and a float, so only that pair is held; Divide's first float takes an int, an unsigned
    int or a float second (full-override 4.6)."""
    out = []
    for number, (sources, targets, operator) in enumerate(info.m_bindings):
        if operator == ASSIGN and len(sources) == 1 and len(targets) == 1:
            source, target = _end_type(info, sources[0]), _end_type(info, targets[0])
            if _is_number_and_vector(source, target):
                out.append(f"binding {number} assigns a {source} onto a {target}")
        elif operator == DIVIDE and len(sources) == 2:
            first, second = (_end_type(info, i) for i in sources)
            if first == "float" and second and second not in NUMBERS:
                out.append(f"binding {number} divides a float by a {second}")
    return out
