"""A key that is retired (a proven switch that is always on): the step that takes it out of a user's file, in a JSON file
and in an ini, from a file an earlier Toolbox really wrote (``samples/settings-v2.json``)."""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite.carry import formats
from annotoolbox.suite.carry.steps import retired
from annotoolbox.suite.carry.steps import toolboxsettings as settings_steps

SAMPLES = Path(__file__).parent / "samples"
RETIRED = (("texture_intake",), ("apps", "islands", "snap_places"), ("view_switches", "vsync_off"))


def _settings_after_retiring() -> formats.SKind:
    """The settings kind as it will be written the day a key is retired: one step appended, the number one higher."""
    now = formats.KINDS["settings"]
    steps = {**now.steps, now.current: retired.dropping(*RETIRED)}
    return replace(now, current=now.current + 1, steps=steps)


def _old_file(tmp_path: Path) -> Path:
    record = json.loads((SAMPLES / "settings-v2.json").read_text(encoding="utf-8"))
    record["format"] = formats.KINDS["settings"].current  # a file of the format before the retiring
    record.pop("settings_version", None)
    record["apps"] = {"islands": {"snap_places": "cell", "brush_falloff": "linear"}}
    record["view_switches"] = {"vsync_off": True, "own_window": False}
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(record, indent=1), encoding="utf-8")
    return path


def test_a_retired_key_is_gone_from_a_carried_file_and_what_the_person_chose_stays(tmp_path):
    kind = _settings_after_retiring()
    before = json.loads(_old_file(tmp_path).read_text(encoding="utf-8"))
    assert "texture_intake" in before
    doc = carry.open(kind, _old_file(tmp_path))
    assert doc.state == carry.CARRIED and doc.data["format"] == kind.current
    assert "texture_intake" not in doc.data and "snap_places" not in doc.data["apps"]["islands"]
    assert (
        doc.data["view_switches"] == {"own_window": False} and doc.data["apps"]["islands"]["brush_falloff"] == "linear"
    )
    assert doc.data["workspace"] == before["workspace"] and doc.data["theme"] == before["theme"]


def test_a_carried_file_is_backed_up_saved_and_then_current_byte_for_byte(tmp_path):
    kind = _settings_after_retiring()
    path = _old_file(tmp_path)
    original = path.read_bytes()
    doc = carry.open(kind, path)
    carry.save(path, doc.data, over=doc)
    assert (tmp_path / f"settings.json.v{doc.format}.bak").read_bytes() == original
    again = carry.open(kind, path)
    assert again.state == carry.CURRENT and again.data == doc.data
    written = path.read_bytes()
    carry.save(path, again.data, over=again)
    assert path.read_bytes() == written  # the current format round-trips unchanged


def test_a_file_already_carried_is_not_touched_again(tmp_path):
    kind = _settings_after_retiring()
    path = _old_file(tmp_path)
    doc = carry.open(kind, path)
    carry.save(path, doc.data, over=doc)
    path.write_text(json.dumps({**doc.data, "texture_intake": "kept: a person's own value"}), encoding="utf-8")
    assert carry.open(kind, path).data["texture_intake"] == "kept: a person's own value"  # the step ran once


def test_a_path_that_is_not_there_or_runs_through_a_value_is_left_alone():
    step = retired.dropping(("a", "b", "c"), ("x",), ("list", "k"))
    record = {"a": {"b": 5}, "list": [1], "keep": 1}
    before = copy.deepcopy(record)
    step(record)
    assert record == before
    emptied = {"a": {"b": {"c": 1}}}
    retired.dropping(("a", "b", "c"))(emptied)
    assert emptied == {"a": {"b": {}}}  # the place stays for the next key


@pytest.mark.parametrize("bad", [(), ("",), ("a", 1)])
def test_a_path_that_names_no_key_is_refused_when_the_step_is_made(bad):
    with pytest.raises(ValueError, match="not a key path"):
        retired.dropping(bad)


def test_the_real_settings_steps_still_run_before_a_retiring_step():
    now = formats.KINDS["settings"]
    assert now.current == settings_steps.CURRENT and sorted(now.steps) == list(range(now.current))
    kind = _settings_after_retiring()
    old = json.loads((SAMPLES / "settings-v2.json").read_text(encoding="utf-8"))
    doc = carry.of_text(kind, json.dumps(old))
    assert doc.state == carry.CARRIED and "texture_intake" not in doc.data and doc.data["format"] == kind.current
