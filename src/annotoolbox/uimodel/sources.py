"""The registry of UI sources: each game's interface as one registered layer the UI tools ask.

``register_source`` adds a ``SUiSource`` (the Toolbox's composition does, ``suite/apps/apps.py``); ``sources()`` lists them in
the order registered and ``source(key)`` finds one. ``add_action`` is the one place that takes a menu entry for a
source's window (the Flash editor's Tools menu), ``actions_of`` lists them. A field the source does not provide is
None. docs/ui/source-layers.md, "The source record".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

PHOENIX, FLASH, OLD = "phoenix", "flash", "old"  # the keys of the three sources the Toolbox carries


@dataclass(frozen=True)
class SUiAction:
    """A menu entry a source's window shows: ``label`` is the text, ``run(window)`` what it does."""

    label: str
    run: Callable[[Any], None]


@dataclass(frozen=True)
class SUiSource:
    """One game's interface as the tools see it.

    ``label`` and ``tip`` are string ids of the switcher's button, ``games`` the games whose files it takes,
    ``make_page(shell)`` its page and ``setting`` the key that keeps its game in the app's state. The rest are the
    layer's parts (docs/ui/source-layers.md), filled as the tools are made neutral."""

    key: str
    label: str
    tip: str
    games: tuple[str, ...]
    make_page: Callable[[Any], Any]
    does_take_game: bool = True  # False: the page holds its one game whatever is chosen
    setting: str = ""
    default_game: str = ""
    drawing: Any = None
    shapes: tuple = ()
    step_seconds: float = 0.0
    apply_shape: Callable[[Any, Any], None] | None = None  # (context, shape): place in a game window's shape
    view_values: Callable[[Any], dict] | None = None  # shape -> the values a view takes to place in it
    make_backdrop: Callable[[], Any] | None = None  # what the scene shows behind its frame: ``items(ctx, frame)``
    checks: Callable[[Any, Any, str, Any, Any], list] | None = None  # (ctx, files, key, frame, root) -> the findings
    hits: Callable[[Any, float, float, Any], list] | None = None  # (frame, x, y, ctx) -> what a click there reaches


@dataclass
class _SRegistry:
    sources: dict[str, SUiSource] = field(default_factory=dict)
    actions: dict[str, dict[str, SUiAction]] = field(default_factory=dict)


_g_registry = _SRegistry()


def register_source(source: SUiSource) -> None:
    """Add a source, or replace the one of its key (the composition registers again on each start)."""
    _g_registry.sources[source.key] = source


def sources() -> tuple[SUiSource, ...]:
    """The registered sources in the order they were first registered."""
    return tuple(_g_registry.sources.values())


def source(key: str) -> SUiSource | None:
    """The source of a key, None for none."""
    return _g_registry.sources.get(key)


def add_action(source_key: str, name: str, action: SUiAction) -> None:
    """Add a menu entry for a source's window under ``name`` (a name added again replaces its entry)."""
    _g_registry.actions.setdefault(source_key, {})[name] = action


def remove_action(source_key: str, name: str) -> None:
    """Take the entry ``name`` away; none of that name is no error."""
    _g_registry.actions.get(source_key, {}).pop(name, None)


def actions_of(source_key: str) -> dict[str, SUiAction]:
    """The menu entries added for a source, by name, in the order added."""
    return dict(_g_registry.actions.get(source_key, {}))


def reset() -> None:
    """Forget every source and action (for tests)."""
    _g_registry.sources.clear()
    _g_registry.actions.clear()
