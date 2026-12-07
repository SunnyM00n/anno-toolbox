"""``SelectionGroup`` and ``SelectionItem``: one selected item by its text ``Id``."""

from __future__ import annotations

from tests.uiedit.uieditfakes import image_node, root_node
from tests.uiengine.components.componentfakes import fake_scope, with_components

from annotoolbox.uiengine import elements
from annotoolbox.uiengine.components import selection
from annotoolbox.uiengine.components.core import SComponentView

GROUP, FIRST, SECOND = 0x71000020, 0x71000021, 0x71000022
WIDGET = "11111111-2222-3333-4444-555555555555"


def _scene(stored: dict, writes: dict | None = None):
    """A file with a group on its root and two items; ``stored`` and ``writes`` by (component id, property id)."""
    root = with_components(root_node(WIDGET), ("d8035913", GROUP))
    nodes = [
        with_components(image_node("One"), ("da57ccf9", FIRST)),
        with_components(image_node("Two"), ("da57ccf9", SECOND)),
    ]
    top = elements.SElement(root, "template")
    for node in nodes:
        top.children.append(elements.SElement(node, "image", top))
    one, two = top.children
    written = {None: {}, one.guid: {}, two.guid: {}}
    for (uid, prop), value in (writes or {}).items():
        written[{GROUP: None, FIRST: one.guid, SECOND: two.guid}[uid]][(uid, prop)] = value
    scope = fake_scope(stored, written)
    scope.m_root, scope.m_by_node = root, {id(e.node): e for e in top.walk()}
    group = SComponentView(scope, None, root, GROUP)
    items = [SComponentView(scope, e.guid, e.node, uid) for e, uid in ((one, FIRST), (two, SECOND))]
    return group, items


IDS = {(FIRST, selection.ITEM_ID): "a", (SECOND, selection.ITEM_ID): "b"}


def test_the_item_with_the_groups_id_is_selected():
    group, (one, two) = _scene(IDS, {(GROUP, selection.SELECTED_ID): "b"})
    assert (selection.selected(one), selection.selected(two)) == (False, True)


def test_a_selected_item_gives_the_group_its_id():
    group, (one, two) = _scene({**IDS, (SECOND, selection.SELECTED): True})
    assert selection.selected_id(group) == "b"
    assert (selection.selected(one), selection.selected(two)) == (False, True)


def test_empty_ids_match_an_empty_selection():
    _group, (one, _two) = _scene({})
    assert selection.selected(one) is True


def test_an_item_without_a_group_is_left_as_stored():
    _group, (one, _two) = _scene(IDS)
    one.scope.m_by_node[id(one.node)].parent = None
    assert selection.selected(one) is None
