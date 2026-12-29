"""The hand-over and layered records of an imported project are read and written through the migration flow."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from annotoolbox.assetedit import handover, layered
from annotoolbox.suite import carry
from annotoolbox.suite.apps import appfolders


def test_a_hand_over_record_of_the_earlier_shape_reads(tmp_path):
    project = SimpleNamespace(folder=tmp_path)
    handover.record_path(project).write_text(json.dumps({"game": "anno117", "files": ["a"]}), encoding="utf-8")
    assert handover.state(project).files == ["a"] and handover.note(project) == ""


@pytest.mark.parametrize("text", [json.dumps({"format": 9, "files": ["a"]}), "{cut"])
def test_a_newer_or_damaged_hand_over_record_is_none_with_a_note_and_never_written_over(tmp_path, text):
    project = SimpleNamespace(folder=tmp_path)
    path = handover.record_path(project)
    path.write_text(text, encoding="utf-8")
    assert handover.state(project) is None and handover.note(project)
    with pytest.raises(handover.CHandoverRefused):
        handover._write_record(project, handover.SRecord())
    assert path.read_text(encoding="utf-8") == text


def test_a_layered_record_is_read_through_the_flow_and_a_newer_one_is_not_replaced(tmp_path):
    project = SimpleNamespace(folder=tmp_path, game="anno117")
    path = tmp_path / appfolders.LAYERED_RECORD
    path.write_text(json.dumps({"patch": "p.xml", "include": "i.xml"}), encoding="utf-8")
    assert appfolders.layered_record(project)["patch"] == "p.xml"
    text = json.dumps({"format": 9, "patch": "p.xml"})
    path.write_text(text, encoding="utf-8")
    assert appfolders.layered_record(project) is None
    with pytest.raises(carry.CProjectFileError):
        carry.save(path, {}, over=carry.open("layered", path))
    assert path.read_text(encoding="utf-8") == text
    assert layered.FORMAT == carry.formats.KINDS["layered"].current
