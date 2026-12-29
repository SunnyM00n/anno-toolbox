"""The Flow mode of the Bindings dock in the UI editor's window: the page that shows, what is drawn, the click and the
menu's choices, and what the selection and "Show all bindings" decide."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiedit import uieditfakes as fakes
from tests.uiedit.uieditfakes import SCENE, open_scene, settle_window

from annotoolbox.formats import phoenixread
from annotoolbox.infra.i18n import tr
from annotoolbox.uiedit import flowmode, flowview
from annotoolbox.uiengine import bindings, flowgraph


def _button_flow() -> tuple[flowgraph.SFlow, bindings.SGraph]:
    root = phoenixread.load(fakes.button_file(), fakes.SCHEMA).m_root
    graph = bindings.read(root)
    return flowgraph.build(root, None, lambda end: f"{end.kind}{end.index}", graph=graph), graph


def test_the_flow_page_shows_when_the_view_action_is_on_and_the_graph_page_otherwise(window):
    open_scene(window, SCENE)
    settle_window(window)
    assert window.graph_pages.currentWidget() is window.graph
    window.flow_action.trigger()
    settle_window(window)
    assert window.graph_pages.currentWidget() is window.flow
    window.flow_action.trigger()
    settle_window(window)
    assert window.graph_pages.currentWidget() is window.graph


def test_a_flow_with_no_node_says_why(window):
    window.flow.show_flow(flowgraph.SFlow(), tr("ui.flow_empty"))
    assert [item.text() for item in window.flow.scene().items() if hasattr(item, "text")] == [tr("ui.flow_empty")]


def test_each_node_is_a_box_and_a_click_on_one_with_a_binding_picks_that_binding(window):
    flow, _graph = _button_flow()
    window.flow.show_flow(flow, "")
    boxes = [item for item in window.flow.scene().items() if item.data(flowview.KEY_ROLE) is not None]
    assert sorted(item.data(flowview.KEY_ROLE) for item in boxes) == ["e0", "e1"]
    assert window.flow.binding_of("e1") == 0 and window.flow.binding_of("zzz") == -1
    assert all(item.toolTip() for item in boxes)


def test_the_menus_choices_set_the_focus_until_another_element_is_selected(window):
    window.m_selected = SimpleNamespace(guid="first")
    flowmode.ask(window, flowgraph.STARTS, "3")
    assert flowmode.focus_of(window) == flowgraph.SFocus(flowgraph.STARTS, "3")
    window.m_selected = SimpleNamespace(guid="second")
    assert flowmode.focus_of(window) == flowgraph.SFocus(flowgraph.ELEMENT, "second")
    window.all_bindings.setChecked(True)
    assert flowmode.focus_of(window) == flowgraph.SFocus()


def test_a_click_on_a_node_asks_the_window_to_select_its_binding(window, monkeypatch):
    flow, graph = _button_flow()
    window.flow.show_flow(flow, "")
    window.m_flow_bindings = graph.bindings
    seen = []
    monkeypatch.setattr(window, "_binding_picked", seen.append)
    window.flow.picked.emit(0)
    assert seen == [graph.bindings[0]]
