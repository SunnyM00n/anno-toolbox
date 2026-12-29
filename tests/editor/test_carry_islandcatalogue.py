"""Island edit files in the Islands list and the island editor's read of them: one file that does not read, or is a newer
Toolbox's, does not fail the whole list; a newer one is read to show and never saved."""

from __future__ import annotations

import json

import pytest

from annotoolbox.editor import islandcatalogue
from annotoolbox.islands import islandedits
from annotoolbox.suite import carry


def test_one_edit_file_that_does_not_read_is_listed_with_why_and_the_others_stay(tmp_path):
    good, bad, newer = tmp_path / "a.json", tmp_path / "b.json", tmp_path / "c.json"
    good.write_text(json.dumps({"format": 1, "source": "data/x/one.a7m"}), encoding="utf-8")
    bad.write_text("{cut", encoding="utf-8")
    newer.write_text(json.dumps({"format": 9, "source": "data/x/two.a7m"}), encoding="utf-8")
    assert islandcatalogue._read_edits(good) == (islandedits.load(good), "")
    edits, problem = islandcatalogue._read_edits(bad)
    assert edits is None and problem
    edits, note = islandcatalogue._read_edits(newer)
    assert edits["source"] == "data/x/two.a7m" and "newer" in note


def test_a_newer_edit_file_is_read_and_never_saved_over(tmp_path):
    path = tmp_path / "isle.json"
    text = json.dumps({"format": 9, "source": "data/x/two.a7m"})
    path.write_text(text, encoding="utf-8")
    assert islandedits.load(path)["source"] == "data/x/two.a7m" and "newer" in islandedits.note(path)
    with pytest.raises(carry.CProjectFileError):
        islandedits.save(path, islandedits.empty())
    assert path.read_text(encoding="utf-8") == text
    assert islandedits.note(None) == "" and islandedits.note(tmp_path / "none.json") == ""
