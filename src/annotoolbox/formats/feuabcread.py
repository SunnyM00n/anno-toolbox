"""A UI movie's ActionScript 3 byte code read whole: the constant pool, methods, classes, scripts and method bodies.

``read(byte_code)`` gives an ``SAbc`` (the ``abcFile`` of Adobe's AVM2 overview: ``feuread.read_abc(tag).abc`` is
its input). Nothing is decoded further than the file's own tables; ``feuabcops`` turns a body's code into
instructions and ``feuscreens`` collects what a screen class does. ``feuabc`` stays the reader that changes strings.
The layout and what the movies of 2205 hold: docs/formats/anno2205-ui-format.md, "ActionScript".
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from .feuread import CFeuError

# fmt: off
# multiname kinds
QNAME, QNAME_A, RTQNAME, RTQNAME_A, RTQNAME_L, RTQNAME_LA = 0x07, 0x0D, 0x0F, 0x10, 0x11, 0x12
MULTINAME, MULTINAME_A, MULTINAME_L, MULTINAME_LA, TYPE_NAME = 0x09, 0x0E, 0x1B, 0x1C, 0x1D
# trait kinds
TRAIT_SLOT, TRAIT_METHOD, TRAIT_GETTER, TRAIT_SETTER, TRAIT_CLASS, TRAIT_FUNCTION, TRAIT_CONST = 0, 1, 2, 3, 4, 5, 6
# a trait's attribute bits (the high nibble of its kind byte)
TRAIT_FINAL, TRAIT_OVERRIDE, TRAIT_METADATA = 0x1, 0x2, 0x4
# a method's flags
METHOD_NEEDS_ARGUMENTS, METHOD_NEEDS_ACTIVATION, METHOD_NEEDS_REST, METHOD_HAS_OPTIONAL = 0x01, 0x02, 0x04, 0x08
METHOD_SETS_DXNS, METHOD_HAS_PARAM_NAMES = 0x40, 0x80
# an instance's flags
INSTANCE_SEALED, INSTANCE_FINAL, INSTANCE_INTERFACE, INSTANCE_PROTECTED_NS = 0x01, 0x02, 0x04, 0x08
# constant kinds (an optional parameter's default, a slot's value)
CONST_UNDEFINED, CONST_STRING, CONST_INT, CONST_UINT, CONST_DOUBLE = 0x00, 0x01, 0x03, 0x04, 0x06
CONST_FALSE, CONST_TRUE, CONST_NULL = 0x0A, 0x0B, 0x0C
CONST_NAMESPACES = (0x05, 0x08, 0x16, 0x17, 0x18, 0x19, 0x1A)
# fmt: on
MAJOR = 46
# [M] 2205's 82 byte code blocks: generic types nest 2 deep and take 1 argument; the limits are 4 times that
MAX_TYPE_DEPTH, MAX_TYPE_ARGUMENTS = 8, 4
_NAME_KINDS = (QNAME, QNAME_A, RTQNAME, RTQNAME_A, RTQNAME_L, RTQNAME_LA, MULTINAME, MULTINAME_A, MULTINAME_L)


@dataclass(frozen=True)
class SNamespace:
    kind: int
    name: int  # string constant


@dataclass(frozen=True)
class SMultiname:
    """One multiname; fields that the kind does not have are 0 (index 0 is "any")."""

    kind: int
    name: int = 0  # string constant
    namespace: int = 0  # namespace constant (QName kinds)
    namespace_set: int = 0  # namespace set constant (Multiname kinds)
    base: int = 0  # TypeName: the multiname of the generic type
    arguments: tuple[int, ...] = ()  # TypeName: the multinames of its type arguments


@dataclass(frozen=True)
class SMethod:
    parameter_types: tuple[int, ...]  # multiname constants, 0 = any
    return_type: int
    name: int  # string constant, 0 = none
    flags: int
    defaults: tuple[tuple[int, int], ...]  # (value index, constant kind) of the last parameters
    parameter_names: tuple[int, ...]  # string constants, empty unless the flag is set


@dataclass(frozen=True)
class SMetadata:
    name: int  # string constant
    items: tuple[tuple[int, int], ...]  # (key, value) string constants; key 0 is a bare value


@dataclass(frozen=True)
class STrait:
    name: int  # multiname
    kind: int  # TRAIT_*
    flags: int  # TRAIT_FINAL | TRAIT_OVERRIDE | TRAIT_METADATA
    slot: int  # slot id (slots, constants, classes, functions) or dispatch id (methods)
    ref: int  # slot/const: type multiname; class: class index; function and methods: method index
    value_index: int = 0  # slot/const: the constant's index in its kind's pool
    value_kind: int = 0
    metadata: tuple[int, ...] = ()


@dataclass(frozen=True)
class SInstance:
    name: int  # multiname
    super_name: int  # multiname, 0 = none
    flags: int
    protected_namespace: int
    interfaces: tuple[int, ...]  # multinames
    constructor: int  # method index
    traits: tuple[STrait, ...]


@dataclass(frozen=True)
class SClass:
    static_initializer: int  # method index
    traits: tuple[STrait, ...]


@dataclass(frozen=True)
class SScript:
    initializer: int
    traits: tuple[STrait, ...]


@dataclass(frozen=True)
class SException:
    start: int
    end: int
    target: int
    type_name: int  # multiname, 0 = any
    variable_name: int  # multiname


@dataclass(frozen=True)
class SBody:
    method: int
    max_stack: int
    local_count: int
    scope_depth_start: int
    scope_depth_max: int
    code: bytes
    exceptions: tuple[SException, ...]
    traits: tuple[STrait, ...]


@dataclass(frozen=True)
class SAbc:
    """A whole byte code file. The constants keep their index: ``strings[0]`` is "" and so on, ``multinames[0]`` None."""

    version: tuple[int, int]  # major, minor
    ints: tuple[int, ...]
    uints: tuple[int, ...]
    doubles: tuple[float, ...]
    strings: tuple[str, ...]
    namespaces: tuple[SNamespace | None, ...]
    namespace_sets: tuple[tuple[int, ...] | None, ...]
    multinames: tuple[SMultiname | None, ...]
    methods: tuple[SMethod, ...]
    metadata: tuple[SMetadata, ...]
    instances: tuple[SInstance, ...]
    classes: tuple[SClass, ...]
    scripts: tuple[SScript, ...]
    bodies: tuple[SBody, ...]

    def bodies_by_method(self) -> dict[int, SBody]:
        """Method index -> its body (abstract and native methods have none); build it once, not per lookup."""
        return {body.method: body for body in self.bodies}

    def multiname_text(self, index: int, depth: int = 0) -> str:
        """A multiname as text: ``flash.display::Sprite``, ``*`` for any, ``Vector.<int>`` for a type name (a type
        name that contains itself, which a file can say, stops at ``MAX_TYPE_DEPTH`` levels)."""
        multiname = self.multinames[index] if 0 < index < len(self.multinames) else None
        if multiname is None:
            return "*"
        if multiname.kind == TYPE_NAME:
            if depth >= MAX_TYPE_DEPTH:
                return "?"
            shown = multiname.arguments[:MAX_TYPE_ARGUMENTS]
            arguments = ",".join(self.multiname_text(argument, depth + 1) for argument in shown)
            return f"{self.multiname_text(multiname.base, depth + 1)}.<{arguments}>"
        name = self.string(multiname.name) if multiname.kind in _NAME_KINDS and multiname.name else "*"
        if multiname.kind in (QNAME, QNAME_A):
            if not 0 <= multiname.namespace < len(self.namespaces):
                raise CFeuError(f"namespace {multiname.namespace} is not in the constant pool")
            space = self.namespaces[multiname.namespace]
            package = self.string(space.name) if space and space.name else ""
            return f"{package}::{name}" if package else name
        return name

    def string(self, index: int) -> str:
        """A string constant; an index outside the pool is a damaged file (``CFeuError``), not an ``IndexError``."""
        if not 0 <= index < len(self.strings):
            raise CFeuError(f"string {index} is not in the constant pool")
        return self.strings[index]


class CReader:
    """The numbers of the byte code: ``u30`` (up to five bytes, seven bits each), bytes, little endian words."""

    def __init__(self, data: bytes, position: int = 0) -> None:
        self.m_data, self.m_position = data, position

    def take(self, count: int) -> bytes:
        end = self.m_position + count
        if count < 0 or end > len(self.m_data):
            raise CFeuError(f"byte code cut off at {self.m_position}")
        data, self.m_position = self.m_data[self.m_position : end], end
        return data

    def u8(self) -> int:
        if self.m_position >= len(self.m_data):
            raise CFeuError(f"byte code cut off at {self.m_position}")
        self.m_position += 1
        return self.m_data[self.m_position - 1]

    def u30(self) -> int:
        data, position, value = self.m_data, self.m_position, 0
        for shift in (0, 7, 14, 21, 28):
            if position >= len(data):
                raise CFeuError(f"byte code cut off at {position}")
            byte = data[position]
            position += 1
            value |= (byte & 0x7F) << shift
            if byte < 0x80:
                break
        self.m_position = position
        return value & 0xFFFFFFFF

    def s32(self) -> int:
        value = self.u30()
        return value - (1 << 32) if value >> 31 else value

    def double(self) -> float:
        return struct.unpack("<d", self.take(8))[0]  # pattern: ok (take checked the length)

    def count(self, what: str) -> int:
        """A table's entry count; a count beyond the bytes left cannot be true (each entry has at least a byte)."""
        count = self.u30()
        if count > len(self.m_data) - self.m_position + 1:
            raise CFeuError(f"{what}: {count} entries do not fit the byte code")
        return count


def _pool(reader: CReader, read_one, what: str, first):
    count = reader.count(what)
    return (first, *(read_one() for _ in range(max(count - 1, 0)))) if count else (first,)


def _multiname(reader: CReader) -> SMultiname:
    kind = reader.u8()
    if kind in (QNAME, QNAME_A):
        namespace = reader.u30()
        return SMultiname(kind, reader.u30(), namespace)
    if kind in (RTQNAME, RTQNAME_A):
        return SMultiname(kind, reader.u30())
    if kind in (RTQNAME_L, RTQNAME_LA):
        return SMultiname(kind)
    if kind in (MULTINAME, MULTINAME_A):
        name = reader.u30()
        return SMultiname(kind, name, namespace_set=reader.u30())
    if kind in (MULTINAME_L, MULTINAME_LA):
        return SMultiname(kind, namespace_set=reader.u30())
    if kind == TYPE_NAME:
        base = reader.u30()
        return SMultiname(kind, base=base, arguments=tuple(reader.u30() for _ in range(reader.count("type arguments"))))
    raise CFeuError(f"multiname kind {kind:#x} at {reader.m_position - 1}")


def _method(reader: CReader) -> SMethod:
    parameter_count = reader.count("parameters")
    return_type = reader.u30()
    types = tuple(reader.u30() for _ in range(parameter_count))
    name, flags = reader.u30(), reader.u8()
    defaults = ()
    if flags & METHOD_HAS_OPTIONAL:
        defaults = tuple((reader.u30(), reader.u8()) for _ in range(reader.count("defaults")))
    names = tuple(reader.u30() for _ in range(parameter_count)) if flags & METHOD_HAS_PARAM_NAMES else ()
    return SMethod(types, return_type, name, flags, defaults, names)


def _metadata(reader: CReader) -> SMetadata:
    name, count = reader.u30(), reader.count("metadata items")
    keys = [reader.u30() for _ in range(count)]
    return SMetadata(name, tuple(zip(keys, [reader.u30() for _ in range(count)], strict=True)))


def _traits(reader: CReader) -> tuple[STrait, ...]:
    out = []
    for _ in range(reader.count("traits")):
        name, kind_byte = reader.u30(), reader.u8()
        kind, flags = kind_byte & 0x0F, kind_byte >> 4
        slot, ref = reader.u30(), reader.u30()
        value_index = value_kind = 0
        if kind in (TRAIT_SLOT, TRAIT_CONST):
            value_index = reader.u30()
            value_kind = reader.u8() if value_index else 0
        elif kind not in (TRAIT_METHOD, TRAIT_GETTER, TRAIT_SETTER, TRAIT_CLASS, TRAIT_FUNCTION):
            raise CFeuError(f"trait kind {kind} at {reader.m_position}")
        metadata = tuple(reader.u30() for _ in range(reader.count("trait metadata"))) if flags & TRAIT_METADATA else ()
        out.append(STrait(name, kind, flags, slot, ref, value_index, value_kind, metadata))
    return tuple(out)


def _instance(reader: CReader) -> SInstance:
    name, super_name, flags = reader.u30(), reader.u30(), reader.u8()
    protected = reader.u30() if flags & INSTANCE_PROTECTED_NS else 0
    interfaces = tuple(reader.u30() for _ in range(reader.count("interfaces")))
    return SInstance(name, super_name, flags, protected, interfaces, reader.u30(), _traits(reader))


def _body(reader: CReader) -> SBody:
    method, max_stack, local_count, scope_start, scope_max = (reader.u30() for _ in range(5))
    code = reader.take(reader.u30())
    exceptions = tuple(SException(*(reader.u30() for _ in range(5))) for _ in range(reader.count("exceptions")))
    return SBody(method, max_stack, local_count, scope_start, scope_max, code, exceptions, _traits(reader))


def read(byte_code: bytes) -> SAbc:
    """The whole file. Raises ``CFeuError`` for another version, a cut-off file, or a kind that is not in the format."""
    if len(byte_code) < 4:
        raise CFeuError("byte code too short")
    minor, major = struct.unpack_from("<HH", byte_code)  # pattern: ok (four bytes checked above)
    if major != MAJOR:
        raise CFeuError(f"not ActionScript 3 byte code (version {major}.{minor})")
    reader = CReader(byte_code, 4)
    ints = _pool(reader, reader.s32, "ints", 0)
    uints = _pool(reader, reader.u30, "uints", 0)
    doubles = _pool(reader, reader.double, "doubles", float("nan"))
    strings = _pool(reader, lambda: reader.take(reader.u30()).decode("utf-8", "surrogateescape"), "strings", "")
    namespaces = _pool(reader, lambda: SNamespace(reader.u8(), reader.u30()), "namespaces", None)
    sets = _pool(reader, lambda: tuple(reader.u30() for _ in range(reader.count("namespace set"))), "sets", None)
    multinames = _pool(reader, lambda: _multiname(reader), "multinames", None)
    methods = tuple(_method(reader) for _ in range(reader.count("methods")))
    metadata = tuple(_metadata(reader) for _ in range(reader.count("metadata")))
    class_count = reader.count("classes")
    instances = tuple(_instance(reader) for _ in range(class_count))
    classes = tuple(SClass(reader.u30(), _traits(reader)) for _ in range(class_count))
    scripts = tuple(SScript(reader.u30(), _traits(reader)) for _ in range(reader.count("scripts")))
    bodies = tuple(_body(reader) for _ in range(reader.count("method bodies")))
    if reader.m_position != len(byte_code):
        raise CFeuError(f"{len(byte_code) - reader.m_position} bytes follow the last method body")
    return SAbc(
        (major, minor), ints, uints, doubles, strings, namespaces, sets, multinames, methods, metadata, instances,
        classes, scripts, bodies,
    )  # fmt: skip
