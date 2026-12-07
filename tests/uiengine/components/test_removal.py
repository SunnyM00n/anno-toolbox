"""``DynamicWidgetRemoval``: a list item that a binding waits on fires ``StartRemovingFromWidget`` on the Delete key and
leaves its list once its animation has called ``RemovingCompleted`` (the items after it move up)."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine import playstate
from annotoolbox.uiengine.components import interactions, removal

DYING = 5
CTX = SimpleNamespace(m_files=SimpleNamespace(root=lambda _template: None))


def _end(uid: int, property_id: int):
    return SimpleNamespace(kind="path", ids=[uid, property_id])


def _graph(*ends):
    return SimpleNamespace(bindings=[SimpleNamespace(sources=list(ends), targets=[])])


def _list():
    return hit("List")


def _item(index: int, graph, values: dict | None = None):
    base = hit("Item", values, parent=_list().trail)
    return replace(base, trail=(*base.trail[:-1], ("Item", index)), scope=SimpleNamespace(m_graph=graph))


def test_a_list_waits_only_where_a_binding_reads_the_start_event():
    assert removal.is_asked([_graph(_end(DYING, removal.START_REMOVING))])
    assert not removal.is_asked([_graph(_end(DYING, removal.COMPLETED))])
    assert not removal.is_asked([_graph()])


def test_the_delete_key_starts_the_removal_of_an_item_that_is_waited_on(carries):
    carries("List", kinds=("list",))
    carries("Item", {removal.GUID: DYING})
    asked, session = _item(2, _graph(_end(DYING, removal.START_REMOVING))), interactions.SSession()
    frame = frame_of(_list(), asked)
    out = interactions.begin_removal(CTX, frame, session, [asked.trail])
    assert out.kept == [(asked.trail, (DYING, removal.START_REMOVING), True)] and "Item" in out.note
    assert interactions.begin_removal(CTX, frame, session, [asked.trail]) is None  # already leaving
    assert session.removing == {(asked.trail, DYING): _list().trail}


def test_an_item_nothing_waits_on_goes_at_once_and_is_not_started():
    plain = _item(0, _graph())
    session = interactions.SSession()
    assert interactions.begin_removal(CTX, frame_of(_list(), plain), session, [plain.trail]) is None


def test_the_item_leaves_when_its_animation_has_called_removing_completed(carries):
    carries("List", kinds=("list",))
    carries("Item", {removal.GUID: DYING})
    graph = _graph(_end(DYING, removal.START_REMOVING))
    running, session = _item(1, graph, {(DYING, removal.START_REMOVING): True}), interactions.SSession()
    session.removing[(running.trail, DYING)] = _list().trail
    assert interactions.finish_removals(CTX, frame_of(_list(), running), session) == []
    done = _item(1, graph, {(DYING, removal.COMPLETED): True})
    assert interactions.finish_removals(CTX, frame_of(_list(), done), session) == [(_list().trail, 1)]
    assert not session.removing


def test_an_item_that_left_the_frame_is_no_longer_waited_for():
    session = interactions.SSession()
    session.removing[((("Gone", 0),), DYING)] = ()
    assert interactions.finish_removals(CTX, frame_of(_list()), session) == [] and not session.removing


def test_a_removed_element_is_skipped_and_the_values_of_the_items_after_it_move_up():
    state, list_trail = playstate.CPlayState(), (("List", None),)
    third, fourth = (*list_trail, ("Item", 2)), (*list_trail, ("Item", 3))
    state.keep("f", (*list_trail, ("Item", 1)), (7,), "gone")
    state.keep("f", third, (7,), "third")
    state.keep("f", fourth, (7,), "fourth")
    state.remove("f", list_trail, 1)
    assert state.m_removed["f"][list_trail] == (1,)
    assert state.m_kept["f"] == {(*list_trail, ("Item", 1)): {(7,): "third"}, third: {(7,): "fourth"}}
    node = state.tree("f")
    inputs = {playstate.PLAY_UID: playstate.SPlayInput(playstate.node_at(node, list_trail))}
    count, element = playstate.scrolled(inputs, 4, lambda i: f"e{i}")
    assert (count, [element(i) for i in range(count)]) == (3, ["e0", "e2", "e3"])


def test_a_second_removal_counts_the_shown_items_and_a_scrolled_list_starts_after_its_first():
    state, list_trail = playstate.CPlayState(), (("List", None),)
    state.scroll("f", list_trail, 1)
    state.remove("f", list_trail, 0)  # the first shown is element 1
    state.remove("f", list_trail, 0)  # now element 2
    assert state.m_removed["f"][list_trail] == (1, 2)
    state.scroll("f", list_trail, 0)
    state.remove("f", list_trail, 1)  # shown: elements 0, 3, 4: the second is 3
    assert state.m_removed["f"][list_trail] == (1, 2, 3)


def test_a_list_is_placed_again_when_an_element_leaves_it():
    old = playstate.freeze({}, {}, None, {})
    new = playstate.freeze({}, {}, None, {(("List", None),): (1,)})
    assert playstate.changed(old, new) == [(("List", None),)]
