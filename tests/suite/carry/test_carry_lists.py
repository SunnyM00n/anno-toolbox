"""The files that were bare JSON lists (the app switches, the import registry) are carried to an object with a format
number and the list under its key; an import's journal goes through the flow."""

from __future__ import annotations

import json

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite.apps import appplugins
from annotoolbox.suite.project import importresume


def test_a_bare_list_of_switched_off_apps_is_read_and_carried_with_a_backup_when_changed(tmp_path):
    path = tmp_path / appplugins.DISABLED_FILE
    path.write_text(json.dumps(["file:a"]), encoding="utf-8")
    assert appplugins.disabled(tmp_path) == {"file:a"}
    appplugins.set_disabled("file:b", True, tmp_path)
    assert json.loads(path.read_text(encoding="utf-8")) == {"format": 1, "ids": ["file:a", "file:b"]}
    assert json.loads((tmp_path / f"{path.name}.v0.bak").read_text(encoding="utf-8")) == ["file:a"]
    assert appplugins.disabled(tmp_path) == {"file:a", "file:b"}


def test_a_newer_list_is_never_replaced(tmp_path):
    path = tmp_path / appplugins.DISABLED_FILE
    text = json.dumps({"format": 9, "ids": ["file:a"]})
    path.write_text(text, encoding="utf-8")
    assert appplugins.disabled(tmp_path) == set()
    with pytest.raises(carry.CProjectFileError):
        appplugins.set_disabled("file:b", True, tmp_path)
    assert path.read_text(encoding="utf-8") == text


def test_a_damaged_list_is_set_aside_when_the_person_changes_a_switch(tmp_path):
    path = tmp_path / appplugins.DISABLED_FILE
    path.write_text("[cut", encoding="utf-8")
    appplugins.set_disabled("file:b", True, tmp_path)
    assert appplugins.disabled(tmp_path) == {"file:b"}
    assert [p.read_text(encoding="utf-8") for p in tmp_path.glob("*.unreadable-*")] == ["[cut"]


def test_the_import_registry_of_the_earlier_shape_is_read_and_carried(tmp_path):
    registry = tmp_path / importresume.PENDING
    folder = tmp_path / "proj"
    folder.mkdir()
    importresume.write_journal(folder, importresume.SJournal(source="x"))
    registry.write_text(json.dumps([str(folder.resolve())]), encoding="utf-8")
    assert [p.folder for p in importresume.pending(registry)] == [folder.resolve()]
    importresume.unregister(registry, folder)
    assert json.loads(registry.read_text(encoding="utf-8")) == {"format": 1, "folders": []}
    assert (tmp_path / f"{registry.name}.v0.bak").is_file()


def test_the_import_journal_has_its_format_and_a_newer_one_is_neither_read_nor_replaced(tmp_path):
    importresume.write_journal(tmp_path, importresume.SJournal(source="x"))
    path = importresume.journal_path(tmp_path)
    assert json.loads(path.read_text(encoding="utf-8"))["format"] == 1
    assert importresume.read_journal(tmp_path).source == "x"
    text = json.dumps({"format": 9, "source": "x"})
    path.write_text(text, encoding="utf-8")
    assert importresume.read_journal(tmp_path) is None
    with pytest.raises(carry.CProjectFileError):
        importresume.write_journal(tmp_path, importresume.SJournal(source="y"))
    assert path.read_text(encoding="utf-8") == text
