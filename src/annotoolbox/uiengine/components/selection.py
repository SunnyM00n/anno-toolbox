"""``SelectionGroup`` and ``SelectionItem``: an item is selected when its ``Id`` is its group's ``SelectedId``, and a
selected item gives the group its ``Id``. The group is the one on the item's parent widget. Start at ``KINDS``.
"""

from __future__ import annotations

from .core import SComponentKind, SComponentView, components_of

GROUP_GUID, ITEM_GUID = "d8035913", "da57ccf9"
SELECTED_ID, ITEM_ID, SELECTED = 0x749A0B9B, 0x7088A1CE, 0x7BEF7206


def _view(scope, element, guid: str) -> SComponentView | None:
    """The component of template ``guid`` on an element of the scope's file, None without one."""
    uid = next((uid for template, uid in components_of(element.node) if template == guid), None)
    if uid is None:
        return None
    return SComponentView(scope, None if element.kind == "template" else element.guid, element.node, uid)


def _group_of(view: SComponentView) -> SComponentView | None:
    element = view.scope.m_by_node.get(id(view.node))  # pattern: ok (the scope's map of its own nodes)
    parent = element.parent if element is not None else None
    return _view(view.scope, parent, GROUP_GUID) if parent is not None else None


def _items_of(view: SComponentView) -> list[SComponentView]:
    element = view.scope.m_by_node.get(id(view.node))  # pattern: ok (the scope's map of its own nodes)
    found = [_view(view.scope, child, ITEM_GUID) for child in element.children] if element is not None else []
    return [item for item in found if item is not None]


def selected_id(view: SComponentView) -> str | None:
    """The ``Id`` of an item that is selected (written or stored); None where none is (the group keeps its own)."""
    found = next((item for item in _items_of(view) if item.given(SELECTED) is True), None)
    return None if found is None else str(found.held(ITEM_ID) or "")


def selected(view: SComponentView) -> bool | None:
    """Whether the item's ``Id`` is its group's ``SelectedId``, compared as texts (two empty ones are equal); None
    for an item without a group."""
    group = _group_of(view)
    if group is None:
        return None
    held = group.written(SELECTED_ID)
    if held is None:
        held = selected_id(group)
    if held is None:
        held = group.held(SELECTED_ID)
    return (view.held(ITEM_ID) or "") == (held or "")


def _item_reads(view: SComponentView, property_id: int) -> tuple:
    group = _group_of(view)
    if group is None:
        return ()
    return (("own", group.uid),) if group.target is None else (("child", group.target),)


def _group_reads(view: SComponentView, property_id: int) -> tuple:
    return tuple(("child", item.target) for item in _items_of(view) if item.target is not None)


KINDS = (
    SComponentKind(GROUP_GUID, {SELECTED_ID: selected_id}, _group_reads),
    SComponentKind(ITEM_GUID, {SELECTED: selected}, _item_reads),
)
