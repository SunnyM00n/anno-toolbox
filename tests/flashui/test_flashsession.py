"""The Flash UI editor's work without a window (``flashui/flashsession``) and the lookups ``gametexts`` took from it."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from annotoolbox.flashui import flashsession, gametexts
from annotoolbox.flashui.uiproject import CProject
from annotoolbox.othergames import ui2205


def test_a_font_file_is_named_as_the_movies_name_it():
    assert flashsession.font_name("roboto_default.ffd") == "Roboto_Default.ffd"


def test_the_build_folders_are_the_mod_and_the_kept_file_db(tmp_path):
    built, backup = flashsession.out_paths(tmp_path)
    assert built == tmp_path / ui2205.OUT_NAME
    assert backup == tmp_path / f"{ui2205.OUT_NAME}-kept" / "file.db"


def test_a_project_that_changes_nothing_builds_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(flashsession, "changes", lambda project, ui_files: {})
    said = []
    assert flashsession.build(CProject(), object(), tmp_path, tmp_path / "x", tmp_path / "out", said.append) is False
    assert said == []


def test_a_folder_that_is_no_anno_2205_install_is_refused(tmp_path):
    assert flashsession.is_game(tmp_path) is False


def test_a_movie_that_does_not_read_raises_the_errors_the_window_catches(tmp_path):
    class CGone(CProject):
        def original(self, ui_files, path):
            raise OSError("gone")

    with pytest.raises(flashsession.READ_ERRORS):
        flashsession.open_movie(object(), "ui/none.feu", CGone())


def test_a_movie_the_project_replaces_or_edits_is_read_as_the_editor_has_it():
    project = SimpleNamespace(m_files={"a.feu": "x.swf"}, m_edits={"b.feu": [1], "c.feu": []})
    assert gametexts.is_changed(project, "a.feu") and gametexts.is_changed(project, "b.feu")
    assert not gametexts.is_changed(project, "c.feu") and not gametexts.is_changed(project, "d.feu")


def test_an_instance_is_found_from_a_placement_row_only():
    assert gametexts.instance_of(None, SimpleNamespace(kind="place", key=(0, 0))) is None
    doc = SimpleNamespace(m_movie=SimpleNamespace(tags=[]), m_defs={})
    assert gametexts.instance_of(doc, None) is None
    assert gametexts.instance_of(doc, SimpleNamespace(kind="sprite", key=(0, 0))) is None
