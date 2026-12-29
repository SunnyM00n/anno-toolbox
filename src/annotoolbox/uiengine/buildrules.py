"""The build rules B1 to B9: what a Phoenix file breaks that the game would not say (the scene fails to load, silently).

One finding record (``SBuildFinding``) with an optional fix (``buildfixes.SFix``) serves the editor's Build tab and the
file check of a mod build. The rules read the file and the schema only; what needs the game's shipped scenes stays
with the caller, which passes in what it knows. ``check_root`` runs them over one decoded file, ``check_data`` decodes
bytes first. The codes are the table of docs/ux-design.md I.7 (``CODES`` maps the rule numbers of the file check).
"""

from __future__ import annotations

import struct
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import partial

from ..formats import phoenixedit, phoenixfields, phoenixread, phoenixwrite
from . import bindings, buildfixes, buildproviders, buildtypes, listlimits, operators
from .fileinfo import BUILTIN_FIRST, NO_END, CFileInfo, component_ids, property_ids

# the game reads a binding's sources and targets and a property path's steps with 16-bit counts
MOST_IN_ONE = 0xFFFF
CUSTOM, CONSTANTS, BINDINGS = "7ff8905c", "8e4aa971", "a4336119"
DATA_PROVIDERS, DATA_PROVIDER_INDEX = "8fda299c", "a86f2815"
TEMPLATE_FIELD = "DataSourceObjectTemplate"
LIST_TYPES = (buildproviders.DATA_SOURCE_ITEM, uuid.UUID("97a6ea9f-2e47-44e3-9f20-d3440c5c32a3").bytes_le)
SIZE_FIELDS = ("Position", "PivotPoint", "Size")
EDIT, BUILD = "edit", "build"  # the profiles of ``check_root``
MOST_PIXELS = 100_000.0  # [I] far past any screen (a 32:9 window is 3,840 wide)
CONTAINER_INSTANCE = "0f561333"  # the type hash of a container widget instance
CODES = {
    1: "B9",
    2: "B9",
    3: "B9",
    4: "B9",
    5: "B9",
    6: "B9",
    14: "B8",
    15: "B7",
    16: "B9",
    17: "B1",
    18: "B1",
    19: "B4",
    20: "B5",
    21: "B6",
    22: "B9",
}


@dataclass(frozen=True)
class SBuildFinding:
    """One rule a file breaks: the rule's number, the file, what is wrong, whether it stops a strict build and whether
    it stops every build (``is_fatal``: the game stops or reads past a list). ``fix`` is what a person can accept;
    ``code`` overrides the code of the rule's number (rule 18 is B1 for a write, B2 for an operator's types)."""

    rule: int
    file: str
    message: str
    is_refusal: bool = True
    is_fatal: bool = False
    code: str = ""
    fix: buildfixes.SFix | None = field(default=None, compare=False)
    subject: str = field(default="", compare=False)  # what it is about, when the message carries counts that move

    @property
    def key(self) -> tuple[int, str, str]:
        """The finding's identity across edits: rule, file and subject (the message where none is given), so a count in
        the message that an edit moves does not make an old finding look new."""
        return self.rule, self.file, self.subject or self.message

    @property
    def tag(self) -> str:
        """B1 to B9."""
        return self.code or CODES.get(self.rule, "")

    def line(self) -> str:
        return f"rule {self.rule} {self.file}: {self.message}"


@dataclass
class SDecoded:
    """A file that decoded: its document and its binding tables."""

    document: phoenixread.CDecoder
    info: CFileInfo


def round_trip(name: str, data: bytes, schema: dict) -> tuple[SDecoded | None, list[SBuildFinding]]:
    """Rules 1 and 2 (B9): the file decodes to its end, writes back byte for byte, with no guessed layout and no type
    the installed game's schema lacks."""
    try:
        document = phoenixread.load(data, schema)
        info = CFileInfo(document.m_root)
    except (ValueError, KeyError, EOFError) as error:
        return None, [SBuildFinding(1, name, f"does not decode ({error})")]
    out = []
    if phoenixwrite.save(document) != data:
        out.append(SBuildFinding(1, name, "does not write back byte for byte"))
    guessed = sorted({kind for kind, gone in document.m_layouts if gone[:1] == ("guessed",)})
    if guessed:
        out.append(SBuildFinding(1, name, f"needs a guessed layout for {', '.join(guessed)}"))
    if document.m_unknown:
        out.append(SBuildFinding(2, name, f"types not in the game's schema: {', '.join(sorted(document.m_unknown))}"))
    return SDecoded(document, info), out


def highest_end(info: CFileInfo) -> int:
    """The highest end index any binding names, the "no end" marker (``NO_END``) left out; -1 for none."""
    return max((i for sources, targets, _ in info.m_bindings for i in (*sources, *targets) if i != NO_END), default=-1)


def lists(name: str, root: dict, info: CFileInfo) -> list[SBuildFinding]:
    """Rule 3 (B9): the lists past 117's longest are named (no limit of the game), and the counts the game reads with 16
    bits stay within them."""
    out = []
    lengths = {**listlimits.lengths(root), "CustomPropertyContainers": len(info.m_custom_containers)}
    longest = {**listlimits.LONGEST, "CustomPropertyContainers": listlimits.LONGEST_CUSTOM}
    for kind, count in lengths.items():
        if count > longest[kind]:
            message = f"{count} {kind}, more than 117's longest ({longest[kind]})"
            out.append(SBuildFinding(3, name, message, False, subject=kind))
    highest = highest_end(info)
    if highest > listlimits.LONGEST_END:
        message = f"binding end {highest}, past 117's highest ({listlimits.LONGEST_END})"
        out.append(SBuildFinding(3, name, message, False, subject="highest end"))
    widest = max((len(side) for sources, targets, _ in info.m_bindings for side in (sources, targets)), default=0)
    deepest = max((len(path) for _, path in info.m_property_containers), default=0)
    for count, what in ((widest, "ends on one side of a binding"), (deepest, "steps in one property path")):
        if count > MOST_IN_ONE:
            message = f"{count} {what}: the game reads at most {MOST_IN_ONE}"
            out.append(SBuildFinding(3, name, message, is_fatal=True, subject=what))
    return out


def ends(name: str, root: dict, info: CFileInfo) -> list[SBuildFinding]:
    """Rule 4 (B9): the binding ends inside the file's index space, every binding with both sides, and the indexes the
    game does not check (a data provider's, a custom property's) inside their lists."""
    out = []
    space = len(info.m_property_containers) + len(info.m_custom_containers) + len(phoenixedit.objects(root, CONSTANTS))
    highest = highest_end(info)
    if highest >= space:
        out.append(
            SBuildFinding(4, name, f"binding end {highest} outside the file's {space} ends", subject="end outside")
        )
    empty = sum(1 for sources, targets, _ in info.m_bindings if not sources or not targets)
    if empty:
        out.append(
            SBuildFinding(4, name, f"{empty} binding(s) without a source or a target", subject="binding without a side")
        )
    indexes = (
        (
            "DataProviderIndex",
            [i for i, _ in info.m_property_containers],
            len(phoenixedit.objects(root, DATA_PROVIDERS)),
        ),
        ("CustomPropertyIndex", info.m_custom_containers, len(info.m_props)),
    )
    for what, found, count in indexes:
        past = sorted({i for i in found if i >= count})
        if past:
            message = f"{what} {past[0]} outside the list of {count}: the game reads past it"
            out.append(SBuildFinding(4, name, message, is_fatal=True, subject=what))
    return out


def places(node: dict, place: str = "root"):
    """Every object of the tree with where it stands (the fields and names above it)."""
    yield node, place
    for entry in node["fields"]:
        for index, child in enumerate(entry["objs"]):
            step = phoenixedit.object_name(child) or f"[{index}]"
            yield from places(child, f"{place}/{entry['field']['name']}/{step}")


def twice_in_one_file(name: str, root: dict) -> list[SBuildFinding]:
    """Rule 6 (B9), inside one file: no object GUID twice. The loader takes the first object for the second, while that
    one is still loading, and waits for it forever."""
    seen: dict[bytes, str] = {}
    out = []
    for node, place in places(root):
        guid = node.get("guid")
        if not guid or not any(guid):
            continue
        if guid in seen:
            message = f"object GUID {guid.hex()} twice in the file: {seen[guid]} and {place}"
            out.append(SBuildFinding(6, name, message, is_fatal=True))
        seen.setdefault(guid, place)
    return out


def templates(root: dict) -> set[str]:
    """The files the objects of ``root`` place as a template."""
    return {ref for node in phoenixedit.walk(root) if (ref := phoenixedit.get_ref(node, "Template"))}


def cycles(roots: dict[str, dict]) -> list[SBuildFinding]:
    """Rule 5 (B9): no file of the set instances itself through a chain of templates (a list's item holding its list)."""
    edges = {name: templates(root) & set(roots) for name, root in roots.items()}
    out, state = [], dict.fromkeys(edges, 0)  # 0 unseen, 1 on the path, 2 done

    def visit(name: str, path: tuple[str, ...]) -> None:
        state[name] = 1
        for child in sorted(edges[name]):
            if state[child] == 1:
                out.append(SBuildFinding(5, name, f"instances itself through {' -> '.join((*path, child))}"))
            elif state[child] == 0:
                visit(child, (*path, child))
        state[name] = 2

    for name in sorted(edges):
        if state[name] == 0:
            visit(name, (name,))
    return out


def sizes(name: str, root: dict) -> list[SBuildFinding]:
    """Rule 16 (B9): no ``Position``, ``PivotPoint`` or ``Size`` float beyond ``MOST_PIXELS`` [I] (or not a number): a
    docking that divided by a zero scale wrote 960,000,000, which no screen shows. All 4,830 of 117's generated files
    of the installed build pass [M]; the largest value is 11,492."""
    out = []
    for node, place in places(root):
        for kind in SIZE_FIELDS:
            value = phoenixfields.get(node, kind)
            if isinstance(value, tuple) and not all(abs(part) <= MOST_PIXELS for part in value):
                shown = ", ".join(f"{part:g}" for part in value)
                out.append(SBuildFinding(16, name, f"{place}: {kind} ({shown}) is beyond {MOST_PIXELS:g}"))
    return out


def non_event_targets(root: dict) -> int:
    """How many ``ValueChange`` bindings of the file have a target known not to be an event: a custom property of another
    type, a constant, or a built-in widget field (an id from ``BUILTIN_FIRST`` on) outside an animation. A target in a
    component or widget type of the engine cannot be told from here and counts as an event."""
    count = 0
    for binding in bindings.read(root).bindings:
        if binding.operator != phoenixedit.VALUE_CHANGE:
            continue
        for end in binding.targets:
            if end.kind == "constant":
                count += 1
            elif end.kind == "own":
                index = int(end.value)  # type: ignore[arg-type]  # an own end's value is its property's index
                props = bindings.custom_properties(root)
                prop = props[index] if index < len(props) else None
                count += prop is None or bindings.property_info(prop)["type"] != phoenixedit.PROPERTY_TYPES["event"]
            elif end.ids and end.ids[-1] >= BUILTIN_FIRST and phoenixedit.ANIMATION not in (m for m, _ in end.steps):
                count += 1
    return count


def value_change(name: str, root: dict, kept: int = 0) -> list[SBuildFinding]:
    """Rule 14 (B8): a binding with the ``ValueChange`` operator whose target is not an event, beyond the ``kept`` ones
    the game's file of that name already has, stops every build. The operator's first evaluation fails on a target that
    is no event, which fails the scene's build; three files of one round stalled the engine's generated-file cache for
    good [M]. A file edited in place keeps its own (counted per file); a binding onto an event passes [I]."""
    if phoenixedit.count_converter(root, phoenixedit.VALUE_CHANGE) > kept and non_event_targets(root):
        message = (
            "a binding with the ValueChange operator onto a target that is no event, which the game's file lacks: "
            "its first evaluation fails and the scene's build with it"
        )
        return [SBuildFinding(14, name, message, is_fatal=True)]
    return []


def empty_templates(name: str, root: dict) -> list[SBuildFinding]:
    """Rule 22 (B9): no container instance has an empty template reference. The engine builds such an instance from no
    widget file and reads address 0 while it builds the scene (round i3-0m: our head's ``RenderTargetContainer``, a bare
    container, crashed every start in the PreTitle state); 117's own 4,830 files have none [M]."""
    return [
        SBuildFinding(
            22,
            name,
            f"container instance {phoenixedit.object_name(node)!r} has no template: the engine crashes building it",
            is_fatal=True,
            subject=f"empty template {phoenixedit.object_name(node)}",
        )
        for node in phoenixedit.walk(root)
        if node["schema_type"] == CONTAINER_INSTANCE
        and node.get("flags") == 2
        and not phoenixedit.get_ref(node, "Template")
    ]


def self_path_candidates(root: dict, info: CFileInfo) -> set[int]:
    """Rule 15's candidates (B7): the first ids of the property containers on the file's own data provider (Self) that are
    neither a component nor a property of the file's root and below the built-in properties (``BUILTIN_FIRST``)."""
    known = component_ids(root) | property_ids(root)
    found = set()
    for index in range(len(info.m_property_containers)):
        end = info.end(index)
        if end is not None and end[0] == [(1, None)] and end[1] and end[1][0] < BUILTIN_FIRST:
            found.add(end[1][0])
    return found - known


def self_path_rows(name: str, foreign: Iterable[int]) -> list[SBuildFinding]:
    """Rule 15 (B7): a property container on the file's own data provider (Self) whose first id is a component of another
    file (``foreign``: the candidates the game's files have as components) and none of this file's root names a component
    the file lacks. A scene with one loads and its build fails with no error, so the boot waits for it for good [M]."""
    return [
        SBuildFinding(
            15, name, f"a Self property container names {first:08x}, a component the file's root lacks", is_fatal=True
        )
        for first in sorted(foreign)
    ]


def types(name: str, info: CFileInfo) -> list[SBuildFinding]:
    """Rule 18 (B1, B2): a plain assignment joins two ends of one type (a coordinate of a vector is a float), and a
    division by a float is not given a vector."""
    return [
        SBuildFinding(18, name, line, is_fatal=True, code="B2" if "divides" in line else "B1")
        for line in buildtypes.type_lines(info)
    ]


def texts(name: str, info: CFileInfo) -> list[SBuildFinding]:
    """Rule 18's text of the scene's data onto a whole number (B1), in every file."""
    return [SBuildFinding(18, name, line, is_fatal=True) for line in buildtypes.text_lines(info)]


def enums(name: str, root: dict, info: CFileInfo) -> list[SBuildFinding]:
    """Rule 19 (B4): an enum constant names its enum asset, in every file; the fix names the asset of the enum property
    the binding joins it with, where there is exactly one."""
    out = []
    for line, number, asset in buildtypes.enum_rows(info):
        fix = (
            None
            if asset is None
            else buildfixes.SFix(
                f"Name the enum asset of constant {number}",
                partial(buildfixes.set_enum_asset, constant=number, asset=asset),
            )
        )
        out.append(SBuildFinding(19, name, line, is_fatal=True, fix=fix))
    return out


def providers(name: str, root: dict, info: CFileInfo) -> list[SBuildFinding]:
    """Rule 20 (B5): the data providers the scene build must resolve do; in every file."""
    return [SBuildFinding(20, name, line, is_fatal=True) for line in buildproviders.provider_lines(root, info)]


def list_files(name: str, root: dict) -> list[SBuildFinding]:
    """Rule 21 (B6): a list widget file (root type a grid or a world list) names the element class its items are bound
    from (``DataSourceObjectTemplate``: a world list cannot do without, a grid hands its item the untyped element), and
    the root's ``DynamicBindingCount`` is the number of bindings flagged ``IsDynamic``, as 117's files have it (the
    engine runs only those for each item). The fix of a wrong count stores the flagged number."""
    out = []
    kind = buildproviders.widget_type(root)
    if kind in LIST_TYPES and phoenixedit.get_ref(root, TEMPLATE_FIELD) is None:
        message = "a list without its DataSourceObjectTemplate (its items get no typed element)"
        out.append(SBuildFinding(21, name, message, is_refusal=kind == LIST_TYPES[0]))
    if phoenixedit.has_field(root, buildfixes.COUNT):
        flagged, stored = buildfixes.flagged_count(root), buildfixes.stored_count(root)
        if flagged != stored:
            fix = buildfixes.SFix(f"Store {flagged} as DynamicBindingCount", buildfixes.set_dynamic_count)
            message = f"{flagged} binding(s) are IsDynamic, DynamicBindingCount is {stored}"
            out.append(SBuildFinding(21, name, message, fix=fix))
    return out


def _per_item_ends(info: CFileInfo) -> set[int]:
    """The indexes of the property container ends whose data path steps through the item or the element."""
    later = (phoenixedit.ITEM, phoenixedit.ELEMENT)
    return {
        index
        for index, (provider, _ids) in enumerate(info.m_property_containers)
        if any(mode in later for mode, _ in info.m_data_paths[provider])
    }


def per_item(name: str, root: dict, info: CFileInfo) -> list[SBuildFinding]:
    """B6, the flag follows the provider: a binding with an end through the item or the element of a list runs once per
    item only when it is flagged ``IsDynamic``; without the flag it is set up once, when no item exists yet. The fix
    flags them and brings the count to the flagged ones."""
    through = _per_item_ends(info)
    nodes = phoenixedit.objects(root, BINDINGS)
    open_ = tuple(
        number
        for number, (sources, targets, _) in enumerate(info.m_bindings)
        if number < len(nodes) and through & {*sources, *targets} and not buildfixes.is_flagged(nodes[number])
    )
    if not open_:
        return []
    fix = buildfixes.SFix(f"Flag {len(open_)} binding(s) IsDynamic", partial(buildfixes.flag_bindings, numbers=open_))
    shown = ", ".join(str(number) for number in open_[:5])
    message = f"binding(s) {shown} run through a list's item or element and are not flagged IsDynamic: not run per item"
    return [SBuildFinding(21, name, message, is_refusal=False, fix=fix)]


def counts(name: str, root: dict, info: CFileInfo) -> list[SBuildFinding]:
    """B3: the operator of a binding stores the number of its inputs, and the operator takes that many; a mismatch fails
    at the first evaluation. The fix stores the number of sources."""
    nodes = phoenixedit.objects(root, BINDINGS)
    out = []
    for number, (sources, _targets, _converter) in enumerate(info.m_bindings):
        operator_nodes = phoenixedit.objects(nodes[number], "ConverterInstance") if number < len(nodes) else []
        if not operator_nodes:
            continue
        node = operator_nodes[0]
        known = operators.OPERATORS.get(f"{node['type']:08x}")
        subject = f"binding {number}"
        if known is not None and not known.inputs[0] <= len(sources) <= known.inputs[1]:
            few, most = known.inputs
            message = f"binding {number}: {known.name} takes {few} to {most} inputs, the binding has {len(sources)}"
            if known.is_range_known:
                out.append(SBuildFinding(3, name, message, is_fatal=True, code="B3", subject=subject))
            else:  # the range is a guess: a note, never fatal
                note = f"{message} (a range the game's files do not confirm)"
                out.append(SBuildFinding(3, name, note, is_refusal=False, code="B3", subject=subject))
        elif phoenixedit.has_field(node, buildfixes.INPUT_COUNT):
            stored = phoenixedit.u32_of(node, buildfixes.INPUT_COUNT)
            if stored and stored != len(sources):
                fix = buildfixes.SFix(
                    f"Store {len(sources)} as the input count of binding {number}",
                    partial(buildfixes.set_input_count, number=number, count=len(sources)),
                )
                message = f"binding {number}: the operator stores {stored} inputs, the binding has {len(sources)}"
                out.append(SBuildFinding(3, name, message, is_fatal=True, code="B3", fix=fix, subject=subject))
    return out


def check_root(
    name: str,
    root: dict,
    *,
    profile: str = EDIT,
    is_scene: bool = False,
    info: CFileInfo | None = None,
    kept_value_changes: int | None = None,
    game_components: Iterable[int] | None = None,
) -> list[SBuildFinding]:
    """The rules of one decoded file, the one list both callers run: B9 lists, ends and GUIDs, B8, sizes, B4, B1, B5,
    B6, and with ``game_components`` (the ids the game's files have as components) B7.

    ``profile`` ``EDIT`` (the editor after an edit) runs the operator types (B1, B2) on every file and also B3 and the
    per-item flag, and B8 against ``kept_value_changes`` (0 where not given). ``BUILD`` (the mod build's file check)
    runs the types on a scene (``is_scene``) only, leaves B3 and the per-item flag out, and leaves B8 to the caller
    unless ``kept_value_changes`` is given. ``info`` is the file's binding tables where the caller has them. The
    rules that read the scene's animations, or other files, stay with their caller."""
    is_edit = profile == EDIT
    try:
        info = info or CFileInfo(root)
    except (KeyError, IndexError, ValueError, struct.error) as error:
        return [SBuildFinding(1, name, f"its binding tables do not read ({error})")]
    out = lists(name, root, info) + ends(name, root, info) + twice_in_one_file(name, root)
    if kept_value_changes is not None or is_edit:
        out += value_change(name, root, kept_value_changes or 0)
    out += sizes(name, root) + enums(name, root, info) + empty_templates(name, root)
    out += texts(name, info) + providers(name, root, info) + list_files(name, root)
    if is_edit or is_scene:
        out += types(name, info)
    if game_components is not None:
        out += self_path_rows(name, self_path_candidates(root, info) & set(game_components))
    if is_edit:
        out += counts(name, root, info) + per_item(name, root, info)
    return out


def check_data(name: str, data: bytes, schema: dict, **options) -> list[SBuildFinding]:
    """Decode ``data`` (rules 1 and 2), then the rules of ``check_root`` over it."""
    found, rows = round_trip(name, data, schema)
    if found is None:
        return rows
    return rows + check_root(name, found.document.m_root, **options)
