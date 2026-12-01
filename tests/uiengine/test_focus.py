"""The focus over synthetic hits: the game's Focus component and a widget type's focus properties, named neighbours,
Tab order, the walk by distance, a focus group that keeps the focus in, and the flags a move gives the widgets."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from annotoolbox.uiengine import focus, layout, playinput
from annotoolbox.uiengine.playstate import SHit

GAME, GROUP = 4, 9  # the component ids on the synthetic instances
TYPED = {"Focusable": 0x3BA8B2A8, "NeighborRight": 0x31AF7BED, "Focused": 0x39937E5A, "OnGotFocus": 0x39D9E819,
         "OnLostFocus": 0x35977E93, "ChildFocused": 0x370211C3}  # fmt: skip


def _hit(name: str, x: float, y: float, values: dict | None = None, parent: tuple = ()) -> SHit:
    element = SimpleNamespace(kind="container", template=f"t-{name}", node={}, name=name)
    trail = (*parent, (name, None))
    return SHit((1.0, 0.0, 0.0, 1.0, x, y), (100.0, 50.0), trail, None, element, values or {})


@pytest.fixture
def components(monkeypatch):
    """Each hit's components and type properties by name: ``set(name, comps, typed)``."""
    table: dict[str, tuple[dict, dict]] = {}
    monkeypatch.setattr(playinput, "comps", lambda ctx, hit: table.get(hit.element.name, ({}, {}))[0])
    monkeypatch.setattr(focus, "type_names", lambda ctx, hit: table.get(hit.element.name, ({}, {}))[1])
    monkeypatch.setattr(playinput, "kinds", lambda ctx, hit: frozenset())
    return lambda name, comps=None, typed=None: table.__setitem__(name, (comps or {}, typed or {}))


def _frame(*hits: SHit) -> layout.SFrame:
    return layout.SFrame((1920.0, 1080.0), hits=list(hits))


def test_the_game_focus_takes_priority_and_can_be_switched_off(components):
    for name in ("A", "B", "C"):
        components(name, {focus.FOCUS: GAME})
    frame = _frame(_hit("A", 0, 0), _hit("B", 200, 0, {(GAME, focus.PRIORITY): 3}),
                   _hit("C", 400, 0, {(GAME, focus.GAME_FOCUSABLE): False}))  # fmt: skip
    found = focus.candidates(None, frame)
    assert [candidate.hit.element.name for candidate in found] == ["A", "B"]
    assert focus.move(found, None, "right").hit.element.name == "B"  # the highest priority starts


def test_a_named_neighbour_wins_over_the_nearest_one(components):
    components("A", {focus.FOCUS: GAME})
    components("B", {focus.FOCUS: GAME})
    components("Far", {focus.FOCUS: GAME})
    frame = _frame(_hit("A", 0, 0, {(GAME, focus.GAME_DIRECTIONS["right"]): "Far"}), _hit("B", 200, 0),
                   _hit("Far", 900, 0))  # fmt: skip
    found = focus.candidates(None, frame)
    assert focus.move(found, (("A", None),), "right").hit.element.name == "Far"
    assert focus.move(found, (("B", None),), "right").hit.element.name == "Far"  # by distance
    assert focus.move(found, (("B", None),), "left").hit.element.name == "A"


def test_a_widget_type_names_its_neighbour_and_may_forbid_the_walk_by_distance(components):
    typed = {**TYPED, "UseNavigationByDistance": 0x38667165}
    components("A", typed=typed)
    components("B", typed=typed)
    components("C", typed=typed)
    frame = _frame(_hit("A", 0, 0, {(TYPED["NeighborRight"],): "C", (0x38667165,): False}), _hit("B", 200, 0),
                   _hit("C", 400, 0, {(0x38667165,): False}))  # fmt: skip
    found = focus.candidates(None, frame)
    assert focus.move(found, (("A", None),), "right").hit.element.name == "C"
    assert focus.move(found, (("C", None),), "left") is None  # no neighbour named, no walk by distance
    assert focus.move(found, (("C", None),), "previous").hit.element.name == "B"


def test_a_focus_group_keeps_the_focus_inside(components):
    components("Popup", {focus.FOCUS_GROUP: GROUP})
    for name in ("In1", "In2", "Out"):
        components(name, {focus.FOCUS: GAME})
    popup = _hit("Popup", 0, 0)
    frame = _frame(popup, _hit("In1", 0, 0, parent=popup.trail), _hit("In2", 0, 200, parent=popup.trail),
                   _hit("Out", 0, 100))  # fmt: skip
    found = focus.candidates(None, frame)
    inner = (*popup.trail, ("In1", None))
    assert focus.move(found, inner, "down").hit.element.name == "In2"  # Out lies nearer, outside the group
    assert focus.move(found, (*popup.trail, ("In2", None)), "next").hit.element.name == "In1"


def test_a_move_sets_the_flags_and_holds_the_events(components):
    components("Panel", {focus.FOCUS: 1}, TYPED)
    components("A", {focus.FOCUS: GAME}, TYPED)
    components("B", {focus.FOCUS: GAME})
    panel = _hit("Panel", 0, 0)
    a, b = _hit("A", 0, 0, parent=panel.trail), _hit("B", 0, 300)
    frame = _frame(panel, a, b)
    kept = focus.change(None, frame, None, a.trail)
    assert (a.trail, (GAME, focus.IS_FOCUSED), True) in kept and (a.trail, (TYPED["OnGotFocus"],), True) in kept
    assert (panel.trail, (1, focus.IS_CHILD_FOCUSED), True) in kept
    assert (panel.trail, (TYPED["ChildFocused"],), True) in kept
    kept = focus.change(None, frame, a.trail, b.trail)
    assert (a.trail, (GAME, focus.LOST), True) in kept and (b.trail, (GAME, focus.RECEIVED), True) in kept
    assert (panel.trail, (1, focus.IS_CHILD_FOCUSED), False) in kept
    assert focus.change(None, frame, b.trail, b.trail) == []


def test_keys_and_pad_buttons_route_to_steps(components):
    assert focus.route("Shift+Tab") == "previous" and focus.route("NumPadEnter") == "press"
    assert focus.route("DpadLeft") == "left" and focus.route("DpadLeft", dpad_navigation_enabled=False) == ""
    assert focus.route("F7") == ""
    components("Config", {focus.NAVIGATION: 2})
    frame = _frame(_hit("Config", 0, 0, {(2, focus.DPAD_NAVIGATION): False}))
    assert not focus.is_dpad_navigating(None, frame) and focus.is_dpad_navigating(None, _frame())
