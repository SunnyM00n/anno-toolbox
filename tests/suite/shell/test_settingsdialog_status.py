"""The settings page's status lines: the Direct3D 12 debug switch, and what each folder and game comes from."""

from __future__ import annotations

import os
import sys
import threading

import pytest

from annotoolbox import paths
from annotoolbox.infra import buildcache
from annotoolbox.infra.i18n import tr
from annotoolbox.othergames import installs
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import settingsdialog, shell


@pytest.fixture(autouse=True)
def _own_cache_folder(tmp_path, monkeypatch):
    monkeypatch.setenv(buildcache.CACHE_ENV_VAR, str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO_D3D12_DEBUG", raising=False)


def page_of(tmp_path, **fields):
    settings = CSettings(workspace=str(tmp_path), **fields)
    return settings, settingsdialog.CSettingsPage(settings)


def test_the_debug_layer_is_a_switch_that_asks_for_a_restart(qt, tmp_path):
    settings, page = page_of(tmp_path, d3d12_debug="gpu")
    assert page.m_d3d12_debug.currentData() == "gpu" and page.values()["d3d12_debug"] == "gpu"
    note = page.m_notes["d3d12_debug"]
    assert note.isHidden() and note.text() == tr("settings.restart_needed")
    page.m_d3d12_debug.setCurrentIndex(page.m_d3d12_debug.findData(""))
    assert settings.d3d12_debug == "" and not note.isHidden()


def test_a_variable_set_outside_is_said_to_win_over_the_setting(qt, tmp_path, monkeypatch):
    _settings, page = page_of(tmp_path)
    cell = page.m_d3d12_debug.parentWidget()
    assert "ANNO_D3D12_DEBUG" not in " ".join(label.text() for label in cell.findChildren(settingsdialog.QLabel))
    monkeypatch.setenv("ANNO_D3D12_DEBUG", "gpu")
    _settings, page = page_of(tmp_path)
    texts = [label.text() for label in page.m_d3d12_debug.parentWidget().findChildren(settingsdialog.QLabel)]
    assert any("ANNO_D3D12_DEBUG" in text and "gpu" in text for text in texts)


def test_the_start_writes_the_setting_into_the_variable_unless_one_is_set(monkeypatch):
    monkeypatch.setenv("ANNO_D3D12_DEBUG", "")  # so that the teardown removes what the start writes
    monkeypatch.delenv("ANNO_D3D12_DEBUG")
    shell.follow_d3d12_debug("1")
    assert os.environ["ANNO_D3D12_DEBUG"] == "1"
    shell.follow_d3d12_debug("gpu")  # the variable is there already: it wins
    assert os.environ["ANNO_D3D12_DEBUG"] == "1"
    monkeypatch.delenv("ANNO_D3D12_DEBUG")
    shell.follow_d3d12_debug("")
    shell.follow_d3d12_debug("verbose")  # not a mode: nothing
    assert "ANNO_D3D12_DEBUG" not in os.environ


def wait_for(page, text: str) -> bool:
    from PySide6.QtTest import QTest

    for _ in range(100):
        if page.m_gpu_encode.text() == text:
            return True
        QTest.qWait(20)
    return False


@pytest.mark.parametrize(("answer", "key"), [(True, "settings.gpu_encode_on"), (False, "settings.gpu_encode_off")])
def test_the_gpu_encoding_is_asked_in_the_background_once_the_rendering_tab_is_shown(
    qt, tmp_path, monkeypatch, answer, key
):
    asked, threads = [], []
    monkeypatch.setattr(
        settingsdialog, "gpu_encoding", lambda: asked.append(1) or threads.append(threading.current_thread()) or answer
    )
    _settings, page = page_of(tmp_path)
    assert page.m_gpu_encode.text() == tr("settings.gpu_encode_pending") and asked == []  # not before it is shown
    page.show_page(settingsdialog.RENDERING)
    assert wait_for(page, tr(key))
    page.show_page(settingsdialog.GENERAL)
    page.show_page(settingsdialog.RENDERING)
    assert asked == [1]  # once
    assert threads and threads[0] is not threading.main_thread()  # the answer comes back through the page's runner


def test_building_the_page_does_not_trip_the_probe_before_the_rendering_tab_exists(qt, tmp_path, monkeypatch):
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args))
    page_of(tmp_path)
    assert errors == []


def test_a_probe_that_cannot_run_reads_as_the_processor(qt, tmp_path, monkeypatch):
    def broken() -> bool:
        raise OSError("no texconv")

    monkeypatch.setattr(settingsdialog, "gpu_encoding", broken)
    _settings, page = page_of(tmp_path)
    page.show_page(settingsdialog.RENDERING)
    assert wait_for(page, tr("settings.gpu_encode_off"))


def captions_under(page, field) -> list[str]:
    return [label.text() for label in field.parentWidget().findChildren(settingsdialog.QLabel)]


def test_the_general_page_shows_the_data_folder_and_what_set_it(qt, tmp_path, monkeypatch):
    monkeypatch.delenv("ANNO_LOCAL_DATA_DIR", raising=False)
    _settings, page = page_of(tmp_path)
    assert page.m_data_folder.text() == str(paths.local_data_dir())
    assert tr("settings.data_folder_hint", var="ANNO_LOCAL_DATA_DIR") in captions_under(page, page.m_data_folder)
    monkeypatch.setenv("ANNO_LOCAL_DATA_DIR", str(tmp_path / "profile"))
    _settings, page = page_of(tmp_path)
    assert page.m_data_folder.text() == str(tmp_path / "profile")
    assert tr("settings.data_folder_env", var="ANNO_LOCAL_DATA_DIR") in captions_under(page, page.m_data_folder)


def test_a_relative_data_folder_variable_is_said_to_be_ignored(qt, tmp_path, monkeypatch):
    monkeypatch.setenv("ANNO_LOCAL_DATA_DIR", "profile")
    _settings, page = page_of(tmp_path)
    assert page.m_data_folder.text() == str(paths.local_data_dir()) != "profile"
    assert tr("settings.data_folder_relative", var="ANNO_LOCAL_DATA_DIR") in captions_under(page, page.m_data_folder)


def lines_of(page) -> dict[str, str]:
    return {key: caption.text() for key, caption in page.m_sources.items() if not caption.isHidden()}


def test_a_game_line_says_whether_its_folder_is_the_variable_s_or_found_here(qt, tmp_path, monkeypatch):
    var = installs.env_var("anno117")
    monkeypatch.delenv(var, raising=False)
    _settings, page = page_of(tmp_path)
    assert lines_of(page) == {}  # no folder and no variable: nothing to say
    here = tmp_path / "game"
    _settings, page = page_of(tmp_path, anno117=str(here))
    assert lines_of(page) == {"anno117": tr("settings.source_machine", game=installs.GAMES["anno117"].name)}
    monkeypatch.setenv(var, str(here))
    _settings, page = page_of(tmp_path, anno117=str(here))
    assert var in lines_of(page)["anno117"] and "another" not in lines_of(page)["anno117"]
    assert lines_of(page)["anno117"] == tr("settings.source_env", game=installs.GAMES["anno117"].name, var=var)


def test_a_variable_that_names_another_folder_is_said_and_the_line_follows_an_edit(qt, tmp_path, monkeypatch):
    var = installs.env_var("anno2070")
    monkeypatch.setenv(var, str(tmp_path / "from-env"))
    _settings, page = page_of(tmp_path, anno2070=str(tmp_path / "mine"))
    other = tr("settings.source_env_other", game=installs.GAMES["anno2070"].name, var=var, folder=tmp_path / "from-env")
    assert lines_of(page)["anno2070"] == other
    page.m_games.m_rows["anno2070"].m_edit.setText(str(tmp_path / "from-env"))
    page.m_games.m_rows["anno2070"].m_edit.editingFinished.emit()
    assert lines_of(page)["anno2070"] == tr("settings.source_env", game=installs.GAMES["anno2070"].name, var=var)
