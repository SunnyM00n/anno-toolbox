"""Files an earlier Toolbox really wrote (``samples/``, from its own writers) open through the flow with their data."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from annotoolbox.suite import carry

SAMPLES = Path(__file__).parent / "samples"


def _copy(tmp_path: Path, name: str) -> Path:
    path = tmp_path / name
    shutil.copy(SAMPLES / name, path)
    return path


def test_a_settings_file_with_the_windows_11_look_is_carried_to_the_winui_look(tmp_path):
    doc = carry.open("settings", _copy(tmp_path, "settings-windows11.json"))
    assert doc.state == carry.CARRIED and doc.data["look"] == "winui3"
    assert doc.data["format"] == carry.formats.KINDS["settings"].current


def test_a_settings_file_holding_its_number_under_the_earlier_key_is_carried_with_its_data(tmp_path):
    original = json.loads((SAMPLES / "settings-v2.json").read_text(encoding="utf-8"))
    doc = carry.open("settings", _copy(tmp_path, "settings-v2.json"))
    assert doc.state == carry.CARRIED and "settings_version" not in doc.data and doc.format == 2
    assert doc.data["workspace"] == original["workspace"] and doc.data["theme"] == original["theme"]


def test_the_first_project_file_and_a_change_set_of_format_2_are_current(tmp_path):
    project = carry.open("project", _copy(tmp_path, "project-first.json"))
    assert project.state == carry.CURRENT and project.data["mod_id"] == "p"
    changes = carry.open("changeset", _copy(tmp_path, "changeset-v2.json"))
    assert changes.state == carry.CURRENT and changes.data["mod_id"] == "my-asset-mod"


@pytest.mark.parametrize(
    ("kind", "name", "key"),
    [("islandedits", "islandedits-version1.json", "objects"), ("provenance", "provenance-version1.json", "links")],
)
def test_a_file_that_held_its_number_under_version_is_carried_with_its_data(tmp_path, kind, name, key):
    doc = carry.open(kind, _copy(tmp_path, name))
    assert doc.state == carry.CARRIED and doc.format == 1 and "version" not in doc.data
    assert doc.data["format"] == carry.formats.KINDS[kind].current and key in doc.data
    carry.save(doc.path, doc.data, over=doc)
    assert (tmp_path / f"{name}.v1.bak").is_file() and carry.open(kind, doc.path).state == carry.CURRENT
