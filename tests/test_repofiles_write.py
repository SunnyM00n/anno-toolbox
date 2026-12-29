"""``repofiles.write_atomic``: a file written whole under a name of its own, the old one kept when the write fails."""

from __future__ import annotations

from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@pytest.fixture
def repofiles(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import repofiles as module

    return module


def test_text_and_bytes_are_written_whole_in_new_folders_and_leave_no_part_file(repofiles, tmp_path):
    repofiles.write_atomic(tmp_path / "a" / "b.json", "{}\n")
    repofiles.write_atomic(tmp_path / "a" / "c.bin", b"\x00\x01")
    assert (tmp_path / "a" / "b.json").read_bytes() == b"{}\n"
    assert (tmp_path / "a" / "c.bin").read_bytes() == b"\x00\x01"
    assert sorted(path.name for path in (tmp_path / "a").iterdir()) == ["b.json", "c.bin"]


def test_a_failed_move_keeps_the_old_file_and_leaves_no_part_file(repofiles, tmp_path, monkeypatch):
    target = tmp_path / "kept.txt"
    target.write_text("old", encoding="utf-8")

    def refuse(source, destination):
        raise OSError("locked")

    monkeypatch.setattr(repofiles.os, "replace", refuse)
    with pytest.raises(OSError, match="locked"):
        repofiles.write_atomic(target, "new")
    assert target.read_text(encoding="utf-8") == "old"
    assert [path.name for path in tmp_path.iterdir()] == ["kept.txt"]
