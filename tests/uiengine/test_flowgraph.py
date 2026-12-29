"""The Flow mode's model without Qt: nodes of the kinds, edges from the bindings, what each focus shows, the collapse of
plain values and the left-to-right placing."""

from __future__ import annotations

from tests.uiedit import uieditfakes as fakes

from annotoolbox.formats import phoenixread
from annotoolbox.uiengine import bindings, flowgraph
from annotoolbox.uiengine.flowgraph import SFlowEdge as Edge
from annotoolbox.uiengine.flowgraph import SFlowNode as Node


def flow_of(name: str, focus=None):
    root = phoenixread.load(getattr(fakes, name)(), fakes.SCHEMA).m_root
    graph = bindings.read(root)
    return flowgraph.build(root, None, lambda end: f"{end.kind}{end.index}", focus, graph), graph


def test_a_pointer_event_bound_to_a_flag_is_an_event_node_an_edge_and_a_flag_node():
    flow, _graph = flow_of("button_file")
    assert {node.key: node.kind for node in flow.nodes} == {"e1": flowgraph.EVENT, "e0": flowgraph.FLAG}
    assert [(edge.source, edge.target, edge.label) for edge in flow.edges] == [("e1", "e0", "Assign")]
    columns = {node.key: node.column for node in flow.nodes}
    assert columns["e1"] < columns["e0"]  # the event first, left to right


def test_an_animation_is_a_node_with_an_edge_to_each_end_it_animates():
    flow, _graph = flow_of("animated_file")
    kinds = {node.key: node.kind for node in flow.nodes}
    assert kinds["a0"] == flowgraph.ANIMATION and kinds["e4"] == flowgraph.STATE
    assert {(edge.source, edge.target) for edge in flow.edges if edge.binding == -1} == {("a0", "e2"), ("a0", "e3")}


def test_the_focus_picks_what_is_shown():
    everything, graph = flow_of("animated_file")
    starts, _ = flow_of("animated_file", flowgraph.SFocus(flowgraph.STARTS, "4"))
    assert {node.key for node in starts.nodes} == {"e4", "e0"}
    animated, _ = flow_of("animated_file", flowgraph.SFocus(flowgraph.ELEMENT, "no such instance"))
    assert animated.nodes == [] and animated.edges == []
    assert len(everything.nodes) > len(starts.nodes) and len(graph.bindings) == 2


def test_the_path_to_an_elements_visibility_walks_back_from_its_flag():
    _flow, graph = flow_of("button_file")
    shown_guid = graph.ends[0].instance or ""
    shown, _graph = flow_of("button_file", flowgraph.SFocus(flowgraph.VISIBLE, shown_guid))
    assert {node.key for node in shown.nodes} == {"e1", "e0"}
    other, _graph = flow_of("button_file", flowgraph.SFocus(flowgraph.VISIBLE, "some other instance"))
    assert other.nodes == []


def test_a_plain_value_with_one_edge_in_and_one_out_is_collapsed_into_one_edge():
    nodes = {
        key: Node(key, kind, key)
        for key, kind in (("a", flowgraph.EVENT), ("b", flowgraph.VALUE), ("c", flowgraph.FLAG))
    }
    edges = flowgraph._collapse(nodes, [Edge("a", "b", "Assign", 0), Edge("b", "c", "Not", 1)])
    assert list(nodes) == ["a", "c"]
    assert [(edge.source, edge.target, edge.label, edge.binding) for edge in edges] == [
        ("a", "c", "Assign › b › Not", 1)
    ]


def test_a_value_with_two_edges_in_is_kept():
    nodes = {key: Node(key, flowgraph.VALUE, key) for key in "abc"}
    edges = [Edge("a", "c", "x", 0), Edge("b", "c", "y", 1)]
    assert flowgraph._collapse(nodes, edges) == edges and list(nodes) == ["a", "b", "c"]


def test_a_cycle_is_cut_where_it_is_met_and_every_node_gets_a_place():
    nodes = {key: Node(key, flowgraph.STATE, key) for key in "abc"}
    placed = flowgraph._place(nodes, [Edge("a", "b", "", 0), Edge("b", "c", "", 1), Edge("c", "a", "", 2)])
    assert sorted(node.key for node in placed) == ["a", "b", "c"]
    assert len({(node.column, node.row) for node in placed}) == 3


def test_more_nodes_than_the_limit_are_left_out_and_counted(monkeypatch):
    monkeypatch.setattr(flowgraph, "LIMIT", 2)
    flow, _graph = flow_of("animated_file")
    assert len(flow.nodes) == 2 and flow.left_out > 0
    assert all(edge.source in {node.key for node in flow.nodes} for edge in flow.edges)
