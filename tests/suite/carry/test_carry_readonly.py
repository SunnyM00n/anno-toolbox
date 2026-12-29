"""A later Toolbox's files are shown and left alone: the project panel, the archive record, the app switches and the
settings of a file another Toolbox replaced while this one ran."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from annotoolbox.suite import carry
from annotoolbox.suite.apps import appplugins
from annotoolbox.suite.project import archivemodbuild, archiverecord
from annotoolbox.suite.project import project as projects
from annotoolbox.suite.settings import CSettings


def _project_of_a_later_toolbox(folder: Path) -> projects.CProject:
    folder.mkdir(parents=True)
    (folder / projects.FILE).write_text(
        json.dumps({"format": 99, "mod_id": "later", "name": "Later"}), encoding="utf-8"
    )
    return projects.CProject.open(folder)


def test_the_project_panel_says_a_later_toolboxs_file_and_cannot_save(qt, tmp_path: Path):
    pytest.importorskip("PySide6")

    from annotoolbox.suite.apps import apps
    from annotoolbox.suite.project.projectpanel import CProjectDialog
    from annotoolbox.suite.shell import shell

    settings = CSettings(workspace=str(tmp_path / "ws"))
    dialog = CProjectDialog(shell.CSuiteWindow([], settings, tmp_path / "settings.json"), apps.parts())
    project = _project_of_a_later_toolbox(tmp_path / "later")
    dialog.load(project)
    assert project.read_only_reason and project.read_only_reason in dialog.m_log.toPlainText()
    assert not dialog.m_buttons["Save"].isEnabled()
    dialog.close()


def test_a_later_toolboxs_archive_record_is_named_not_taken_for_none(tmp_path: Path):
    project = projects.CProject(tmp_path)
    archiverecord.record_path(tmp_path).write_text(json.dumps({"format": 99}), encoding="utf-8")
    assert archiverecord.record_note(tmp_path)
    with pytest.raises(ValueError, match="99"):
        archivemodbuild.package({}, project, None, lambda _line: None)


def _switch_file(folder: Path, name: str, text: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")


def test_a_damaged_or_later_switch_file_is_not_taken_for_empty(tmp_path: Path):
    folder = tmp_path / "apps"
    appplugins.set_disabled("folder:a", True, folder)
    assert appplugins.disabled(folder) == {"folder:a"} and not appplugins.switches_note(folder)
    _switch_file(folder, appplugins.DISABLED_FILE, "{not json")  # damaged: the last good state stands, and it is said
    assert appplugins.disabled(folder) == {"folder:a"} and appplugins.switches_note(folder)
    _switch_file(folder, appplugins.DISABLED_FILE, json.dumps({"format": 99, "ids": []}))  # a later Toolbox's
    assert appplugins.disabled(folder) == {"folder:a"} and appplugins.switches_note(folder)
    with pytest.raises(carry.CProjectFileError):  # and never written over
        appplugins.set_disabled("folder:b", True, folder)


def test_a_switch_file_that_never_read_starts_with_every_app_as_it_ships(tmp_path: Path):
    folder = tmp_path / "other"
    _switch_file(folder, appplugins.ENABLED_FILE, "[[")
    assert appplugins.enabled(folder) == set() and appplugins.switches_note(folder)
    assert appplugins.is_off("folder:x", True, folder) is False and appplugins.is_off("folder:x", False, folder) is True


def test_settings_that_another_toolbox_replaced_with_a_later_file_are_not_written_over(tmp_path: Path):
    path = tmp_path / "settings.json"
    settings = CSettings(workspace=str(tmp_path / "ws"))
    settings.save(path)
    loaded = CSettings.load(path)
    later = json.dumps({"format": 99, "theme": "dark"})
    path.write_text(later, encoding="utf-8")  # a later Toolbox's start rewrote it while this one runs
    loaded.save(path)
    assert path.read_text(encoding="utf-8") == later
    assert loaded.is_read_only and loaded.read_only_reason


def test_settings_that_another_toolbox_of_this_version_wrote_are_saved_over_as_before(tmp_path: Path):
    path = tmp_path / "settings.json"
    CSettings(workspace=str(tmp_path / "ws")).save(path)
    loaded = CSettings.load(path)
    other = CSettings.load(path)
    other.theme = "dark"
    other.save(path)
    loaded.save(path)
    assert not loaded.is_read_only and path.is_file()


def test_build_and_install_leads_the_project_page_and_no_other_button_does(qt, tmp_path: Path):
    from annotoolbox.suite.apps import apps
    from annotoolbox.suite.project.projectpanel import CProjectDialog
    from annotoolbox.suite.shell import shell

    settings = CSettings(workspace=str(tmp_path / "ws"))
    dialog = CProjectDialog(shell.CSuiteWindow([], settings, tmp_path / "settings.json"), apps.parts())
    assert [name for name, button in dialog.m_buttons.items() if button.isDefault()] == ["Build & install"]
    dialog.close()
