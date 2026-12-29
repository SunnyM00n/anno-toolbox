"""The Flash UI editor's edit file is read and written through the migration flow: never over a newer Toolbox's file or one
that does not read."""

from __future__ import annotations

import json

import pytest

from annotoolbox.flashui.uiproject import CProject
from annotoolbox.suite import carry


def test_an_edit_file_is_written_with_its_format_and_read_back(tmp_path):
    path = tmp_path / "edits.json"
    project = CProject(path, m_files={"a.swf": "b.swf"})
    project.save()
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == carry.formats.KINDS["flashedits"].current
    assert CProject.load(path).m_files == {"a.swf": "b.swf"}


@pytest.mark.parametrize("text", [json.dumps({"format": 9, "movies": {}}), "{cut"])
def test_a_newer_or_damaged_edit_file_is_refused_and_never_written_over(tmp_path, text):
    path = tmp_path / "edits.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="newer|Couldn't"):
        CProject.load(path)
    with pytest.raises(carry.CProjectFileError):
        CProject(path).save()
    assert path.read_text(encoding="utf-8") == text
