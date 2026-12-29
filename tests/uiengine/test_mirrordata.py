"""uiengine.mirrordata: the game mirror's logic with no window."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import mirrordata


def _files():
    entries = {
        "menu": SimpleNamespace(path="p/menu", is_scene=True),
        "panel": SimpleNamespace(path="p/panel", is_scene=False),
    }
    return SimpleNamespace(m_entries=entries, scene_states=lambda paths: ["options"] if paths == ["p/panel"] else [])


def test_a_scene_shows_a_file_itself_by_a_state_that_places_it_or_by_a_part():
    stack = [SimpleNamespace(state="a", scene="menu"), SimpleNamespace(state="options", scene="o"),
             SimpleNamespace(state="c", scene="c")]  # fmt: skip
    parts = {"c": [SimpleNamespace(file="panel")]}
    assert mirrordata.showing(_files(), stack, parts, "menu") == ["a"]
    assert mirrordata.showing(_files(), stack, parts, "panel") == ["options", "c"]
    assert mirrordata.showing(_files(), stack, parts, "unknown") == []


def test_a_point_falls_on_a_pixel_only_inside_the_picture():
    assert mirrordata.pixel_at(50, 25, 0.5, (200, 100), (200, 100)) == (100, 50)
    assert mirrordata.pixel_at(-1, 0, 1.0, (10, 10), (10, 10)) is None
    assert mirrordata.pixel_at(10, 0, 1.0, (10, 10), (10, 10)) is None


def test_a_push_says_what_became_of_it():
    states = ["a", "b"]
    assert mirrordata.push_message(None, states)[1] is False
    assert mirrordata.push_message(RuntimeError("down"), states)[1] is False
    assert "down" in mirrordata.push_message(RuntimeError("down"), states)[0]
    refused = SimpleNamespace(is_ok=False, message="no", status="bad")
    assert "no" in mirrordata.push_message(refused, states)[0] and not mirrordata.push_message(refused, states)[1]
    taken, is_taken = mirrordata.push_message(SimpleNamespace(is_ok=True), states)
    assert is_taken and "a, b" in taken
