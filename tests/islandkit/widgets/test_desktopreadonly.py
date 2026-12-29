"""An island whose edit file is a later Toolbox's opens read-only, with the reason shown."""

from __future__ import annotations

import json
from pathlib import Path

from tests.islandkit.islandkitfakes import FakeEditor

from annotoolbox.islandkit import sessionopen
from annotoolbox.islands import islandedits


def test_an_edit_file_of_a_later_toolbox_opens_the_island_read_only_with_its_reason(tmp_path: Path):
    path = tmp_path / "island.json"
    path.write_text(json.dumps({"format": islandedits.VERSION + 1}), encoding="utf-8")
    editor = FakeEditor()
    editor.m_edits_path = path
    _, island, session = sessionopen.open_session(editor, {"editable": True})
    assert session.m_readonly and island["readonly"]
    assert island["edit_note"] == islandedits.note(path) and island["edit_note"]


def test_an_edit_file_that_reads_leaves_the_island_editable(tmp_path: Path):
    editor = FakeEditor()
    editor.m_edits_path = tmp_path / "none.json"
    _, island, session = sessionopen.open_session(editor, {"editable": True})
    assert not session.m_readonly and not island["edit_note"]
