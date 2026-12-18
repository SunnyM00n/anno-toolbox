"""``uimodel/sources``: the registry of UI sources and the actions added for a source's window."""

from __future__ import annotations

import pytest

from annotoolbox.uimodel import sources
from annotoolbox.uimodel.sources import SUiAction, SUiSource


@pytest.fixture(autouse=True)
def _empty_registry():
    sources.reset()
    yield
    sources.reset()


def _source(key: str, games: tuple[str, ...] = ("anno117",)) -> SUiSource:
    return SUiSource(key, f"label.{key}", f"tip.{key}", games, lambda shell: (key, shell))


def test_sources_are_listed_in_the_order_they_were_first_registered():
    sources.register_source(_source("b"))
    sources.register_source(_source("a"))
    assert [found.key for found in sources.sources()] == ["b", "a"]
    assert sources.source("a") is not None and sources.source("none") is None


def test_a_source_registered_again_replaces_the_old_one_in_its_place():
    sources.register_source(_source("a"))
    sources.register_source(_source("b"))
    newer = _source("a", ("anno1800",))
    sources.register_source(newer)
    assert [found.key for found in sources.sources()] == ["a", "b"] and sources.source("a") is newer


def test_a_source_has_no_layer_parts_until_they_are_given():
    found = _source("a")
    assert found.make_page("shell") == ("a", "shell")
    assert (found.hits, found.checks, found.apply_shape) == (None,) * 3
    assert found.shapes == () and found.step_seconds == 0.0 and found.does_take_game


def test_actions_are_kept_per_source_by_name_and_taken_away_again():
    first, second = SUiAction("One", lambda window: None), SUiAction("Two", lambda window: None)
    sources.add_action("flash", "x", first)
    sources.add_action("flash", "x", second)  # the same name replaces
    sources.add_action("old", "y", first)
    assert sources.actions_of("flash") == {"x": second} and list(sources.actions_of("old")) == ["y"]
    sources.remove_action("flash", "x")
    sources.remove_action("flash", "x")  # none of that name: no error
    assert sources.actions_of("flash") == {} and sources.actions_of("nowhere") == {}


def test_the_list_a_caller_gets_is_a_copy():
    sources.add_action("flash", "x", SUiAction("One", lambda window: None))
    sources.actions_of("flash").clear()
    assert list(sources.actions_of("flash")) == ["x"]


def test_reset_forgets_sources_and_actions():
    sources.register_source(_source("a"))
    sources.add_action("a", "x", SUiAction("One", lambda window: None))
    sources.reset()
    assert sources.sources() == () and sources.actions_of("a") == {}
