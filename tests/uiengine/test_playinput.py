"""The hit test on synthetic hits: the masks over a widget cut where a point reaches it, a click blocker keeps the
widgets under it from the point, and a mouse handler that is off takes no press."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from annotoolbox.uiengine import layout, playinput
from annotoolbox.uiengine.layout import SClip
from annotoolbox.uiengine.playstate import SHit

HANDLER, BLOCK = 3, 8


def _hit(name: str, x: float, values: dict | None = None, clips: tuple = (), parent: tuple = ()) -> SHit:
    element = SimpleNamespace(kind="container", template=f"t-{name}", node={}, name=name)
    return SHit((1.0, 0.0, 0.0, 1.0, x, 0.0), (100.0, 100.0), (*parent, (name, None)), None, element, values or {},
                clips)  # fmt: skip


@pytest.fixture
def table(monkeypatch):
    """Each hit's components and kinds by name: ``set(name, comps, kinds)``."""
    found: dict[str, tuple[dict, frozenset]] = {}
    monkeypatch.setattr(playinput, "comps", lambda ctx, hit: found.get(hit.element.name, ({}, frozenset()))[0])
    monkeypatch.setattr(playinput, "kinds", lambda ctx, hit: found.get(hit.element.name, ({}, frozenset()))[1])
    return lambda name, comps=None, kinds=(): found.__setitem__(name, (comps or {}, frozenset(kinds)))


def test_a_point_outside_the_masks_does_not_reach_the_widget():
    viewport = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (50.0, 100.0))
    hit = _hit("Row", 0.0, clips=(viewport,))
    assert playinput.contains(hit, 25.0, 50.0) and not playinput.contains(hit, 75.0, 50.0)
    exclusive = SClip((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), (50.0, 100.0), soft={"ExclusiveMask": True})
    assert playinput.contains(_hit("Row", 0.0, clips=(exclusive,)), 75.0, 50.0)


def test_a_click_blocker_keeps_what_lies_under_it(table):
    table("Panel", {playinput.BLOCKER: BLOCK})
    table("World", kinds={"button"})
    table("Close", kinds={"button"})
    panel = _hit("Panel", 0.0)
    frame = layout.SFrame((1920.0, 1080.0), hits=[_hit("World", 0.0), panel, _hit("Close", 0.0, parent=panel.trail)])
    assert [hit.element.name for hit in playinput.under(frame, 50.0, 50.0)] == ["World", "Panel", "Close"]
    assert [hit.element.name for hit in playinput.under(frame, 50.0, 50.0, ctx=True)] == ["Panel", "Close"]
    off = layout.SFrame(frame.size, hits=[frame.hits[0], _hit("Panel", 0.0, {(BLOCK, playinput.BLOCKER_ENABLED): 0})])
    assert len(playinput.under(off, 50.0, 50.0, ctx=True)) == 2


def test_a_button_that_is_a_click_blocker_blocks_too(table):
    table("World", kinds={"button"})
    table("Shield", kinds={"button"})
    frame = layout.SFrame(
        (1920.0, 1080.0), hits=[_hit("World", 0.0), _hit("Shield", 0.0, {(playinput.CLICK_BLOCKER,): True})]
    )
    assert [hit.element.name for hit in playinput.under(frame, 50.0, 50.0, ctx=True)] == ["Shield"]


def test_a_mouse_handler_that_does_not_react_lets_the_press_through(table):
    mouse = playinput.MOUSE[0]
    table("Below", kinds={"button"})
    table("Glass", {mouse: HANDLER}, kinds={"mouse"})
    below, glass = _hit("Below", 0.0), _hit("Glass", 0.0, {(HANDLER, playinput.REACT_TO_CLICKS): False})
    assert playinput.target(None, [below, glass]) is below
    assert playinput.target(None, [below, _hit("Glass", 0.0)]).element.name == "Glass"
