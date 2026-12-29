"""A live recording is written through the migration flow: never over a file that does not read or is a newer Toolbox's."""

from __future__ import annotations

import json

import pytest

from annotoolbox.suite import carry
from annotoolbox.uiengine import liverecord


def _held() -> liverecord.SHeld:
    return liverecord.SHeld("file.xml", "anno117", "1", "now", ["Normal"], [], False)


def test_a_recording_is_written_with_its_format_and_read_back(tmp_path):
    recordings = liverecord.CRecordings(tmp_path)
    path = recordings.save(_held())
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == carry.formats.KINDS["liverecord"].current
    assert recordings.load("anno117", "file.xml").states == ["Normal"]


@pytest.mark.parametrize("text", [json.dumps({"format": 9, "file_key": "file.xml"}), "{cut"])
def test_a_newer_or_damaged_recording_is_never_written_over(tmp_path, text):
    recordings = liverecord.CRecordings(tmp_path)
    path = recordings.path("anno117", "file.xml")
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    with pytest.raises(OSError):  # the callers' "not recorded" path
        recordings.save(_held())
    assert path.read_text(encoding="utf-8") == text
