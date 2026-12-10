"""The fixture the interaction components' tests share."""

from __future__ import annotations

import pytest


@pytest.fixture
def carries(monkeypatch):
    """``carries(name, {guid: uid}, kinds)`` says which components the widget ``name`` has, and its kinds for
    ``playinput``."""
    from annotoolbox.uiengine import playinput  # needs numpy, which the light install lacks

    found: dict[str, tuple[dict, frozenset]] = {}
    monkeypatch.setattr(playinput, "comps", lambda ctx, placed: found.get(placed.element.name, ({}, frozenset()))[0])
    monkeypatch.setattr(playinput, "kinds", lambda ctx, placed: found.get(placed.element.name, ({}, frozenset()))[1])
    return lambda name, components=None, kinds=(): found.__setitem__(name, (components or {}, frozenset(kinds)))
