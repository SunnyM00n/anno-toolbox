"""The Flash UI editor's own ini goes into the Toolbox's settings (``carry/steps/flashini``, step 2 of the settings), from an
ini its ``QSettings`` really wrote (``samples/flashui.ini``)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite.carry.steps import flashini

SAMPLES = Path(__file__).parent / "samples"
KEPT = {
    "game": "D:\\Games\\Anno 2205",
    "out": "D:\\Mods\\Build 2205",
    "export": "D:\\Pictures\\Flash",
    "text_language": "deu",
}


@pytest.fixture
def ini(tmp_path, monkeypatch) -> Path:
    path = tmp_path / "flashui.ini"
    shutil.copy(SAMPLES / "flashui.ini", path)
    monkeypatch.setenv(flashini.ENVIRONMENT, str(path))
    return path


def _settings(**more) -> str:
    record = json.loads((SAMPLES / "settings-v2.json").read_text(encoding="utf-8"))
    record["format"] = 2
    record.pop("settings_version", None)
    return json.dumps({**record, **more})


def test_the_ini_a_qsettings_wrote_is_read_the_way_it_was_written(ini):
    values = flashini.read_ini(ini)
    assert {key: values[key] for key in flashini.KEYS} == KEPT and values["carry/format"] == "1"


def test_the_inis_values_become_the_flash_entry_and_the_ini_stays_where_it_is(ini):
    original = ini.read_bytes()
    doc = carry.of_text("settings", _settings())
    assert doc.state == carry.CARRIED and doc.data["apps"]["ui"]["flash"] == KEPT
    assert ini.read_bytes() == original and not list(ini.parent.glob("*.bak"))  # the flow touches no file but by save


def test_a_file_opened_and_not_saved_gives_its_values_again_the_next_time(ini, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(_settings(), encoding="utf-8")
    first = carry.open("settings", path)  # a run that loads and never saves: a read-only command, --smoke, a crash
    second = carry.open("settings", path)
    assert first.data["apps"]["ui"]["flash"] == KEPT and second.data["apps"]["ui"]["flash"] == KEPT
    carry.save(path, second.data, over=second)  # saved: the file is at the format after the step
    assert carry.open("settings", path).state == carry.CURRENT


def test_a_value_the_settings_already_hold_wins_and_the_earlier_apps_entry_moves_in(ini):
    apps = {"ui": {"kind": "flash", "flash": {"game": "E:/Anno"}}, "flashui": {"text_language": "eng"}}
    flash = carry.of_text("settings", _settings(apps=apps)).data["apps"]["ui"]
    assert flash["flash"] == {**KEPT, "game": "E:/Anno", "text_language": "eng"} and flash["kind"] == "flash"
    assert "flashui" not in carry.of_text("settings", _settings(apps=apps)).data["apps"]


def test_an_ini_of_a_later_toolbox_is_left_where_it_is(ini):
    ini.write_text(ini.read_text(encoding="utf-8").replace("format=1", "format=99"), encoding="utf-8")
    doc = carry.of_text("settings", _settings())
    assert "ui" not in doc.data.get("apps", {}) and ini.is_file()


def test_no_ini_is_no_entry(tmp_path, monkeypatch):
    monkeypatch.setenv(flashini.ENVIRONMENT, str(tmp_path / "none.ini"))
    assert (
        "apps" not in carry.of_text("settings", _settings()).data
        or "ui" not in carry.of_text("settings", _settings()).data["apps"]
    )


def test_a_file_already_carried_does_not_read_the_ini_again(ini):
    doc = carry.of_text("settings", _settings(format=3))
    assert ini.is_file() and "flash" not in doc.data.get("apps", {}).get("ui", {})
