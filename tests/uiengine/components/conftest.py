"""The fixture the interaction components' tests share."""

from __future__ import annotations

import pytest

from annotoolbox.uiengine import playinput


@pytest.fixture
def carries(monkeypatch):
    """``carries(name, {guid: uid}, kinds)`` says which components the widget ``name`` has, and its kinds for
    ``playinput``."""
    found: dict[str, tuple[dict, frozenset]] = {}
    monkeypatch.setattr(playinput, "comps", lambda ctx, placed: found.get(placed.element.name, ({}, frozenset()))[0])
    monkeypatch.setattr(playinput, "kinds", lambda ctx, placed: found.get(placed.element.name, ({}, frozenset()))[1])
    return lambda name, components=None, kinds=(): found.__setitem__(name, (components or {}, frozenset(kinds)))
