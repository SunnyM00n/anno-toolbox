"""What a file's bindings and custom properties lead to in the files and tables around it: the checks the game's scene
build needs and ``innerrefs`` (a file against itself) cannot make.

``check(root, root_of)`` is the entry (a decoded file's root, and ``files.root`` to read the file an instance places).
It resolves each binding end through the placed file, its widget type and the built-ins, checks each custom property's
default against its declared type and compares the types at both ends of a plain assignment. A Self path into a
component the file's own root lacks fails the game's whole scene build, so it is an error; the rest are warnings.
The editor's save and Problems dock use it. docs/ui/phoenix-engine.md, "Loading and building a scene".
"""

from __future__ import annotations

import math
from collections.abc import Callable

from ..formats import phoenixedit, phoenixfields
from . import bindings, elements, innerrefs, operators
from .innerrefs import ERROR, WARNING, SIssue

CUSTOM_RANGE, BUILTIN_RANGE = 1, 8  # the top nibble of a custom property's and of a built-in's UniqueId
VALUE_TYPES = {phoenixfields.BOOL: "bool", phoenixfields.I32: "int", phoenixfields.U32: "int", phoenixfields.FLOAT: "float",
               phoenixfields.STRING: "string", phoenixfields.VEC2: "vec2", phoenixfields.VEC3: "vec3"}  # fmt: skip
NUMBERS = ("int", "float")
GENERIC_KINDS = ("container", "group")  # a container's widget class is the placed file's: any built-in may be its
RootOf = Callable[[str], dict | None]


def _issue(level: str, code: str, **params: object) -> SIssue:
    return SIssue(level, code, tuple(params.items()))


def _end_owner(end: bindings.SEnd, root: dict, held: dict[str, dict]) -> dict | None:
    """The instance a path end sits on: the file's own root for a Self path, else the instance it names."""
    if end.mode == bindings.SELF and len(end.steps) == 1:
        return root
    return held.get(end.instance or "")


def _placed_root(owner: dict, root: dict, root_of: RootOf) -> dict | None:
    """The root of the file ``owner`` places (None: it places none, or the file is not known)."""
    if owner is root:
        return None
    key = phoenixfields.get(owner, "Template") if elements.kind_of(owner) == "container" else None
    return root_of(str(key)) if key else None


def _path_issues(end: bindings.SEnd, root: dict, held: dict[str, dict], root_of: RootOf) -> list[SIssue]:
    ids = end.ids
    owner = _end_owner(end, root, held)
    if not ids or owner is None or any(mode in innerrefs.OTHER_FILE_MODES for mode, _ in end.steps):
        return []
    first, range_ = ids[0], ids[0] >> 28
    placed = _placed_root(owner, root, root_of)
    if range_ == innerrefs.COMPONENT_RANGE:
        if owner is root:  # rule: the root of a file holds the components its own Self paths name
            if first not in innerrefs.unique_ids(root):
                return [_issue(ERROR, "self_component", n=end.index, uid=f"{first:08x}")]
        elif placed is not None and first not in innerrefs.unique_ids(placed):
            return [_issue(WARNING, "end_placed_component", n=end.index, uid=f"{first:08x}")]
    elif range_ == CUSTOM_RANGE:
        known = {
            int(phoenixfields.get(prop, "UniqueId", 0) or 0) for prop in bindings.custom_properties(placed or root)
        }
        if (placed is not None or owner is root) and first not in known:
            return [_issue(WARNING, "end_property", n=end.index, uid=f"{first:08x}")]
    elif range_ == BUILTIN_RANGE and owner is not root:
        kind = elements.kind_of(owner)
        if kind not in GENERIC_KINDS and first not in {builtin.uid for builtin in phoenixfields.builtins_of(kind)}:
            return [_issue(WARNING, "end_builtin", n=end.index, uid=f"{first:08x}", kind=kind)]
    return []


def _declared(prop: dict) -> str | None:
    """The value type a custom property declares (``VALUE_TYPES``' word), None for one no word is known for."""
    return VALUE_TYPES.get(phoenixfields.TYPE_CODES.get(int(phoenixfields.get(prop, "PropertyType", 0) or 0), -1))


def _defaults(root: dict) -> list[SIssue]:
    """Each custom property whose default holds another type than the property declares, or a number the game cannot
    hold."""
    out = []
    for prop in bindings.custom_properties(root):
        given = phoenixfields.get(prop, "DefaultValue")
        wanted = phoenixfields.TYPE_CODES.get(int(phoenixfields.get(prop, "PropertyType", 0) or 0))
        if not (isinstance(given, tuple) and len(given) == 2 and isinstance(given[0], int)) or wanted is None:
            continue
        parts = given[1] if isinstance(given[1], (tuple, list)) else (given[1],)
        is_wrong = given[0] not in (0, wanted) and not (wanted == phoenixfields.U32 and given[0] == phoenixfields.I32)
        is_unholdable = any(isinstance(p, float) and not math.isfinite(p) for p in parts)
        if is_wrong or is_unholdable:
            out.append(_issue(WARNING, "default_type", name=phoenixedit.object_name(prop) or "", wanted=wanted,
                              found=given[0]))  # fmt: skip
    return out


def _end_type(end: bindings.SEnd, props: list[dict]) -> str | None:
    """The value type an end carries: a custom property's, a constant's, a built-in's; None when none is known."""
    if end.field in (2, 3, 4):
        return "float"
    if end.kind == "own":
        return _declared(props[end.value]) if isinstance(end.value, int) and end.value < len(props) else None
    if end.kind == "constant":
        return VALUE_TYPES.get(end.value[0]) if isinstance(end.value, tuple) else None
    builtin = phoenixfields.BUILTIN_BY_ID.get(end.ids[-1]) if end.ids else None
    return builtin.vtype if builtin is not None and builtin.vtype in set(VALUE_TYPES.values()) else None


def _assignments(root: dict) -> list[SIssue]:
    """A plain assignment whose source and target hold values of different kinds (a number into a text, a flag into a
    vector); numbers of both kinds fit each other."""
    graph = bindings.read(root)
    out = []
    for n, binding in enumerate(graph.bindings):
        if binding.operator != operators.ASSIGN or len(binding.sources) != 1 or len(binding.targets) != 1:
            continue
        source, target = (_end_type(end, graph.properties) for end in (binding.sources[0], binding.targets[0]))
        if source and target and source != target and not (source in NUMBERS and target in NUMBERS):
            out.append(_issue(WARNING, "end_types", n=n, source=source, target=target))
    return out


def check(root: dict, root_of: RootOf) -> list[SIssue]:
    """Every cross-file finding of a widget file's or a scene's root: the ends that lead nowhere, defaults of the wrong
    type and assignments between kinds of value."""
    held = innerrefs.held_by_guid(root)
    out = [issue for end in bindings.read(root).ends if end.kind == "path"
           for issue in _path_issues(end, root, held, root_of)]  # fmt: skip
    return [*out, *_defaults(root), *_assignments(root)]
