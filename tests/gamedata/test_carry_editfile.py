"""The text edit file is written through the migration flow: never over a file that does not read or is a newer Toolbox's,
and never over one that changed since it was read."""

from __future__ import annotations

import json

import pytest

from annotoolbox.gamedata.texts.editfile import CEditFile, SEdit
from annotoolbox.suite import carry


def test_an_edit_file_round_trips_with_its_format(tmp_path):
    path = tmp_path / "anno117.json"
    edits = CEditFile("anno117")
    edits.put("english", "1", SEdit("Hello"))
    edits.save(path)
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == 1
    assert CEditFile.load(path).get("english", "1") == SEdit("Hello")


@pytest.mark.parametrize("text", [json.dumps({"format": 9, "game": "anno117"}), "{cut"])
def test_a_newer_or_damaged_edit_file_is_never_written_over(tmp_path, text):
    path = tmp_path / "anno117.json"
    path.write_text(text, encoding="utf-8")
    edits = CEditFile("anno117")
    edits.put("english", "1", SEdit("Hello"))
    with pytest.raises(carry.CProjectFileError):
        edits.save(path)
    assert path.read_text(encoding="utf-8") == text


def test_an_edit_file_that_changed_since_it_was_read_is_not_overwritten(tmp_path):
    path = tmp_path / "anno117.json"
    CEditFile("anno117").save(path)
    edits = CEditFile.load(path)
    path.write_text(json.dumps({"format": 1, "game": "anno117", "texts": {"english": {"7": {"text": "other"}}}}))
    with pytest.raises(carry.CProjectFileChanged):
        edits.save(path)
    assert "other" in path.read_text(encoding="utf-8")
