"""The Flow mode's model, without Qt: a file's events, states, animations, timers and flags as nodes and its bindings
as edges, read from the bindings and the animations (no new data), laid out left to right.

``build(root, library, describe, focus)`` is the entry. A node is an end of a binding (or an animation); an edge is one
source end to one target end of a binding, labelled with its operator. ``SFocus`` picks what is shown, because a file may
hold hundreds of bindings: what touches an element, everything an end starts, the path to an element's visibility, or
all. Chains of plain values are collapsed. Read only. docs/ui-editor-rework.md, section 10.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..formats import phoenixedit
from . import bindings
from .library import CLibrary
from .scopevalues import POINTER_EVENTS

EVENT, STATE, ANIMATION, TIMER, FLAG, VALUE = "event", "state", "animation", "timer", "flag", "value"
ELEMENT, STARTS, VISIBLE, ALL = "element", "starts", "visible", "all"  # what ``SFocus`` shows
EVENT_TYPE = 9  # a custom property's type number for an event (``library.TYPE_NAMES``)
VISIBLE_ID = phoenixedit.BUILTIN["Visible"]
LIMIT = 60  # nodes shown at most before the view says it left some out [I]


@dataclass(frozen=True)
class SFocus:
    """What to show: ``ELEMENT`` with an instance GUID, ``STARTS`` with an end's index, ``VISIBLE`` with an instance
    GUID, or ``ALL``."""

    kind: str = ALL
    value: str = ""


@dataclass(frozen=True)
class SFlowNode:
    key: str
    kind: str
    label: str
    column: int = 0
    row: int = 0
    instance: str = ""  # the instance GUID an end stands on ("": the widget itself, an own end or an animation)


@dataclass(frozen=True)
class SFlowEdge:
    source: str
    target: str
    label: str
    binding: int = -1  # the binding's index in ``graph.bindings``; -1 for an animation's own edge


@dataclass
class SFlow:
    nodes: list[SFlowNode] = field(default_factory=list)
    edges: list[SFlowEdge] = field(default_factory=list)
    left_out: int = 0  # nodes beyond ``LIMIT`` that are not shown


def kind_of(end: bindings.SEnd, graph: bindings.SGraph, library: CLibrary | None) -> str:
    """What an end is in the flow: an event, a state (an own value), a timer's, a visibility flag, or a plain value."""
    if end.kind == "own":
        prop = graph.properties[end.value] if isinstance(end.value, int) and end.value < len(graph.properties) else None
        return EVENT if prop is not None and bindings.property_info(prop)["type"] == EVENT_TYPE else STATE
    if end.kind != "path" or not end.ids:
        return VALUE
    last = end.ids[-1]
    if last == VISIBLE_ID:
        return FLAG
    found = library.m_by_uid.get(last) if library is not None else None
    if last in POINTER_EVENTS or (found is not None and found[1].ptype == EVENT_TYPE):
        return EVENT
    owner = library.m_by_uid.get(end.ids[0]) if library is not None else None
    if owner is not None and "timer" in owner[0].name.lower():
        return TIMER
    return VALUE


def _animations(root: dict) -> list[tuple[str, list[int]]]:
    """Each animation's name and the indices of the ends its tracks animate."""
    return [
        (
            phoenixedit.object_name(animation) or "",
            [
                int(phoenixedit.u32_of(track, bindings.TRACK_INDEX))
                for track in phoenixedit.objects(animation, "Tracks")
            ],
        )
        for animation in phoenixedit.objects(root, "AnimationInstances")
    ]


def _neighbours(edges: list[SFlowEdge]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    after: dict[str, set[str]] = {}
    before: dict[str, set[str]] = {}
    for edge in edges:
        after.setdefault(edge.source, set()).add(edge.target)
        before.setdefault(edge.target, set()).add(edge.source)
    return after, before


def _reach(starts: set[str], steps: dict[str, set[str]]) -> set[str]:
    seen, queue = set(starts), list(starts)
    while queue:
        for nxt in steps.get(queue.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def _chosen(focus: SFocus, graph: bindings.SGraph, edges: list[SFlowEdge]) -> set[str]:
    """The node keys ``focus`` shows."""
    after, before = _neighbours(edges)
    if focus.kind == STARTS:
        return _reach({f"e{focus.value}"}, after)
    if focus.kind == VISIBLE:
        flags = {
            f"e{end.index}"
            for end in graph.ends
            if end.kind == "path" and (end.instance or "") == focus.value and end.ids[-1:] == [VISIBLE_ID]
        }
        return _reach(flags, before)
    if focus.kind == ELEMENT:
        here = {f"e{end.index}" for end in graph.ends if bindings.passes({focus.value})(end)}
        return _reach(here, after) | _reach(here, before)
    return {key for edge in edges for key in (edge.source, edge.target)}


def _collapse(nodes: dict[str, SFlowNode], edges: list[SFlowEdge]) -> list[SFlowEdge]:
    """A plain value with one edge in and one out is left out: its two edges become one that names it."""
    changed = True
    while changed:
        changed = False
        for key, node in nodes.items():
            incoming = [edge for edge in edges if edge.target == key]
            outgoing = [edge for edge in edges if edge.source == key]
            if (
                node.kind == VALUE
                and len(incoming) == 1
                and len(outgoing) == 1
                and incoming[0].source != outgoing[0].target
            ):
                joined = SFlowEdge(
                    incoming[0].source, outgoing[0].target, f"{incoming[0].label} › {node.label} › {outgoing[0].label}",
                    outgoing[0].binding,
                )  # fmt: skip
                edges = [edge for edge in edges if edge not in (incoming[0], outgoing[0])] + [joined]
                del nodes[key]
                changed = True
                break
    return edges


def _place(nodes: dict[str, SFlowNode], edges: list[SFlowEdge]) -> list[SFlowNode]:
    """Columns by the longest way in from a node with nothing before it (a cycle is cut where it is met), rows in the
    order the nodes were met."""
    after, before = _neighbours(edges)
    depth: dict[str, int] = {}

    def settle(key: str, trail: frozenset[str]) -> int:
        if key in depth:
            return depth[key]
        parents = [parent for parent in before.get(key, ()) if parent not in trail and parent in nodes]
        depth[key] = 1 + max((settle(parent, trail | {key}) for parent in parents), default=-1)
        return depth[key]

    for key in nodes:
        settle(key, frozenset())
    rows: dict[int, int] = {}
    placed = []
    for key, node in sorted(nodes.items(), key=lambda pair: (depth[pair[0]], pair[1].label, pair[0])):
        column = depth[key]
        placed.append(SFlowNode(key, node.kind, node.label, column, rows.get(column, 0), node.instance))
        rows[column] = rows.get(column, 0) + 1
    return placed


def build(
    root: dict,
    library: CLibrary | None,
    describe: Callable[[bindings.SEnd], str],
    focus: SFocus | None = None,
    graph: bindings.SGraph | None = None,
) -> SFlow:
    """The flow of the file ``root`` as ``focus`` shows it. ``describe`` words an end; ``graph`` is ``bindings.read(root)``
    where the caller has it already."""
    focus = focus or SFocus()
    graph = graph or bindings.read(root)
    edges: list[SFlowEdge] = []
    for number, binding in enumerate(graph.bindings):
        for source in binding.sources:
            for target in binding.targets:
                edges.append(SFlowEdge(f"e{source.index}", f"e{target.index}", binding.op_name, number))
    nodes: dict[str, SFlowNode] = {}
    for number, (name, indices) in enumerate(_animations(root)):
        nodes[f"a{number}"] = SFlowNode(f"a{number}", ANIMATION, name)
        edges += [SFlowEdge(f"a{number}", f"e{index}", "", -1) for index in indices if index < len(graph.ends)]
    for end in graph.ends:
        nodes[f"e{end.index}"] = SFlowNode(
            f"e{end.index}", kind_of(end, graph, library), describe(end), instance=end.instance or ""
        )
    chosen = _chosen(focus, graph, edges)
    kept = [edge for edge in edges if edge.source in chosen and edge.target in chosen]
    wanted = {key for edge in kept for key in (edge.source, edge.target)}
    nodes = {key: node for key, node in nodes.items() if key in wanted}
    kept = _collapse(nodes, kept)
    left_out = max(0, len(nodes) - LIMIT)
    if left_out:
        keep = set(list(nodes)[:LIMIT])
        nodes = {key: node for key, node in nodes.items() if key in keep}
        kept = [edge for edge in kept if edge.source in nodes and edge.target in nodes]
    return SFlow(_place(nodes, kept), kept, left_out)
