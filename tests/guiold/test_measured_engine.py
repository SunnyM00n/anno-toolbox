"""The engine's measured rules read their record: switched off, each one assumes nothing."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.guiold import eventscripts2070, measured, scene


def test_a_widget_keeps_its_stored_scale_without_the_record():
    events = [SimpleNamespace(type="MouseExit", script="MainMenuUtils.ButtonScaleDown(arg.Sender)")]
    assert eventscripts2070.rest_scale(events) == 0.8
    with measured.without("start_at_exit_scale"):
        assert eventscripts2070.rest_scale(events) is None


def test_a_missing_text_id_shows_what_the_lookup_gives_without_the_record():
    files = SimpleNamespace(has_text=lambda _ident: False, text=lambda ident: f"#{ident}")
    assert scene.text_of(files, {"TEXT": "142504"}) == ""
    with measured.without("missing_text_is_empty"):
        assert scene.text_of(files, {"TEXT": "142504"}) == "#142504"
