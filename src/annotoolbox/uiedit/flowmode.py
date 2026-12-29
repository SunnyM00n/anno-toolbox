"""The Bindings dock's two pages in the UI editor's window (Qt): the node graph of the bindings and, beside it, their flow.

``pages`` makes both and the stack that holds them (``window.graph``, ``window.flow``, ``window.graph_pages``);
``add_view_actions`` adds View > Show all bindings and View > Show the bindings as a flow; ``show`` draws whichever page
is on for the selection. A node's menu asks for what an event starts or the path to a flag; another selection puts the
choice back. docs/apps/ui-editor.md, "Flow of the bindings".
"""

from __future__ import annotations

from PySide6.QtWidgets import QStackedWidget

from ..infra.i18n import tr
from ..uiengine import bindings, flowgraph
from .flowview import CFlowView
from .graphview import CBindingGraph


def pages(window) -> None:
    """The graph page, the flow page and the stack that shows one of them."""
    window.graph, window.flow = CBindingGraph(), CFlowView()
    window.graph_pages = QStackedWidget()
    window.graph_pages.addWidget(window.graph)
    window.graph_pages.addWidget(window.flow)
    window.m_flow_focus = None  # what a node's menu asked for and the selection it was asked on; None: none
    window.m_flow_bindings = []
    window.flow.picked.connect(lambda number: window._binding_picked(window.m_flow_bindings[number]))
    window.flow.focus_asked.connect(lambda kind, value: ask(window, kind, value))


def add_view_actions(window, view) -> None:
    """View > Show all bindings (not only the selection's) and View > Show the bindings as a flow."""
    window.all_bindings = view.addAction(tr("ui.show_all_bindings_not_only"), window._show_graph)
    window.all_bindings.setCheckable(True)
    window.flow_action = view.addAction(tr("ui.flow_mode"), window._show_graph)
    window.flow_action.setCheckable(True)


def _selected(window) -> str:
    return window.m_selected.guid if window.m_selected is not None else ""


def ask(window, kind: str, value: str) -> None:
    """A node's menu choice: show what an event starts, or the path to a flag, until another element is selected."""
    window.m_flow_focus = (flowgraph.SFocus(kind, value), _selected(window))
    window._show_graph()


def focus_of(window) -> flowgraph.SFocus:
    """What the flow shows: the menu's choice, else everything with "Show all bindings", else the selection's."""
    if window.m_flow_focus is not None and window.m_flow_focus[1] == _selected(window):
        return window.m_flow_focus[0]
    if window.all_bindings.isChecked() or window.m_selected is None:
        return flowgraph.SFocus()
    return flowgraph.SFocus(flowgraph.ELEMENT, window.m_selected.guid)


def show(window, root: dict, describe, graph: bindings.SGraph) -> bool:
    """Draw the flow when its action is on and bring its page forward; False (the graph page shows) otherwise."""
    on = window.flow_action.isChecked()
    window.graph_pages.setCurrentWidget(window.flow if on else window.graph)
    if not on:
        return False
    library = window.game.m_library if window.game is not None else None
    flow = flowgraph.build(root, library, describe, focus_of(window), graph)
    window.m_flow_bindings = graph.bindings
    window.flow.show_flow(flow, tr("ui.flow_empty"))
    window.docks["Bindings"].setWindowTitle(tr("ui.title.flow_shown", nodes=len(flow.nodes), edges=len(flow.edges)))
    return True
