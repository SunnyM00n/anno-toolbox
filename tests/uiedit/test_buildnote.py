"""The game build of a kept file in the UI editor's window: a file kept in the project notes the build, a later open says
which kept files were saved against another one, and nothing is said where the build is not known."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiedit.uieditfakes import SCENE, open_scene, settle_window

from annotoolbox.infra.i18n import trn
from annotoolbox.uiedit import buildnote
from annotoolbox.uiengine import builds


def _with_build(window, build: str | None) -> None:
    window.game_data = SimpleNamespace(m_build=build)


def test_keeping_a_file_notes_the_build_it_was_saved_against(window):
    open_scene(window, SCENE)
    settle_window(window)
    _with_build(window, "391198200")
    buildnote.keep(window, "ui/kept", b"data")
    saved = builds.CBuilds.load(buildnote._record_path(window))
    assert saved.m_builds == {"ui/kept": "391198200"}


def test_keeping_a_file_before_the_build_is_known_notes_nothing(window):
    open_scene(window, SCENE)
    settle_window(window)
    _with_build(window, None)
    buildnote.keep(window, "ui/kept", b"data")
    assert builds.CBuilds.load(buildnote._record_path(window)).m_builds == {}


def test_a_later_open_counts_the_files_of_another_build(window):
    open_scene(window, SCENE)
    settle_window(window)
    _with_build(window, "1")
    buildnote.keep(window, "ui/a", b"x")
    buildnote.keep(window, "ui/b", b"y")
    assert buildnote.older(window, "1") == []
    assert buildnote.older(window, "2") == ["ui/a", "ui/b"]
    assert buildnote.older(window, None) == []
    buildnote.say(window, "2")
    assert window.statusBar().currentMessage() == trn("ui.builds_older", 2)
