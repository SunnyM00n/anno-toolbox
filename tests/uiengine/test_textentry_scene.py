"""A TextField and a SearchInput placed in a synthetic scene: the input knows them as text entry, a press reaches them,
and the typed text kept for the session reaches the widget's values (docs/apps/ui-editor.md "Play mode")."""

from __future__ import annotations

import pytest
from tests.uiengine.entryfakes import SCENE, placed

from annotoolbox.uiengine import layout, playinput, playstate, textentry


@pytest.fixture
def scene(tmp_path):
    return placed(tmp_path)


def test_the_input_knows_the_text_field_and_the_search_box_as_text_entry(scene):
    ctx, frame, _files = scene
    kinds = {hit.element.name: playinput.kinds(ctx, hit) for hit in frame.hits}
    assert "textfield" in kinds["Name"] and "search" not in kinds["Name"]
    assert "search" in kinds["Filter"] and "textfield" not in kinds["Filter"]


def test_a_press_on_either_reaches_it_as_a_control(scene):
    ctx, frame, _files = scene
    for hit in frame.hits:
        assert playinput.reacts(ctx, hit)


def test_the_typed_text_kept_for_the_session_is_the_widgets_text(scene):
    ctx, frame, files = scene
    name = next(hit for hit in frame.hits if hit.element.name == "Name")
    rule, out = textentry.rules(False, lambda _uid, default: default), playinput.SOutcome()
    edit, _ = textentry.insert(textentry.SEdit(), rule, "Ada")
    for path, value in textentry.values(rule, edit, False).items():
        playinput.write(ctx, frame, name, path, value, out)
    state = playstate.CPlayState()
    for trail, path, value in out.kept:
        state.keep(SCENE, trail, path, value)
    ctx.m_play = state.trees(SCENE)
    after = layout.place(SCENE, files.root(SCENE), ctx)
    again = next(hit for hit in after.hits if hit.element.name == "Name")
    assert again.values[(textentry.TEXT,)] == "Ada" and again.values[(textentry.DISPLAYED,)] == "Ada"
