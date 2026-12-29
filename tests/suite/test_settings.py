"""The Toolbox's settings: what is missing for the games, and where the data folder is, on temp folders only."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from annotoolbox.infra import keptplace
from annotoolbox.paths import local_data_dir
from annotoolbox.suite import settings as st
from annotoolbox.suite.carry.steps import toolboxsettings as steps


def touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")


def test_the_two_main_games_are_checked_by_their_install_records(tmp_path):
    s = st.CSettings(anno117=str(tmp_path / "117"), anno2070=str(tmp_path / "2070"), workspace=str(tmp_path / "w"))
    found = s.problems()
    assert any("Anno 117 not found" in p and "Anno117.exe" in p for p in found)
    assert any("Anno 2070 not found" in p and "Anno5.exe" in p and "data0.rda" in p for p in found)
    touch(tmp_path / "117" / "Bin" / "Win64" / "Anno117.exe")
    touch(tmp_path / "2070" / "Anno5.exe")
    assert any("Anno 2070 not found" in p for p in s.problems())  # 2205 has an exe and data0.rda too: both are needed
    touch(tmp_path / "2070" / "maindata" / "data0.rda")
    s.mods = str(tmp_path / "mods")
    assert s.problems() == []
    assert st.is_2070(tmp_path / "2070") and not st.is_2070(tmp_path / "117")


def test_the_settings_folder_is_the_tools_data_folder():
    assert st.appdata() == local_data_dir()


def test_the_index_folder_of_a_game_is_its_install_in_the_cache_root_and_without_a_folder_the_workspaces(tmp_path):
    settings = st.CSettings(workspace=str(tmp_path / "ws"), anno117=str(tmp_path / "game"))
    assert settings.index_dir("anno117") == keptplace.install_folder_of("anno117", tmp_path / "game")
    assert keptplace.toolbox_root() in settings.index_dir("anno117").parents
    assert settings.index_dir("anno1800") == tmp_path / "ws" / "game-index" / "anno1800"
    assert settings.old_index_dir("anno117") == tmp_path / "ws" / "game-index" / "anno117"
    other = st.CSettings(workspace=str(tmp_path / "ws"), anno117=str(tmp_path / "other"))
    assert other.index_dir("anno117") != settings.index_dir("anno117")  # one folder per install


def test_an_empty_workspace_falls_back_to_the_data_folder_and_a_relative_one_stays_for_every_reader(
    tmp_path, monkeypatch
):
    from annotoolbox.converterapp import gamefiles
    from annotoolbox.gamedata.assets import assetgame
    from annotoolbox.modmgr import archivegames
    from annotoolbox.suite.project import project

    monkeypatch.setattr(st, "detect", dict)
    monkeypatch.setattr(st, "appdata", lambda: tmp_path / "app")
    fallback = tmp_path / "app" / "workspace"
    path = tmp_path / st.SETTINGS_FILE
    path.write_text('{"workspace": ""}', encoding="utf-8")
    assert Path(st.CSettings.load(path).workspace) == fallback
    path.write_text('{"workspace": "rel/ws"}', encoding="utf-8")
    assert st.CSettings.load(path).workspace == "rel/ws"  # kept: the setup page shows it (problems)
    assert project.folder_of(st.CSettings(workspace="")) == fallback
    assert assetgame.cache_dir("") == fallback / "asset-cache"
    relative = st.CSettings(workspace="rel/ws")  # kept as it is, and every reader uses that one folder
    assert project.folder_of(relative) == Path("rel/ws")
    assert assetgame.cache_dir("rel/ws") == Path("rel/ws") / "asset-cache"
    assert relative.index_dir("anno1800") == Path("rel/ws") / "game-index" / "anno1800"
    assert gamefiles.fresh_folder(relative, "anno1800").parts[:2] == ("rel", "ws")
    assert archivegames.loose_for(relative, "anno117").m_root.parts[:2] == ("rel", "ws")
    assert relative.problems(())  # and the problems name it
    assert project.folder_of(st.CSettings(workspace="", project=str(tmp_path / "p"))) == tmp_path / "p"
    assert st.CSettings.load(tmp_path / "none.json").workspace == str(fallback)


def test_a_look_stored_under_its_earlier_name_is_read_as_the_look_that_took_its_place(tmp_path, monkeypatch):
    import json

    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text('{"look": "windows11", "backdrop": false}', encoding="utf-8")
    settings = st.CSettings.load(path)
    assert settings.look == "winui3" and settings.backdrop is False
    assert settings.acrylic is False  # the pop-ups' material is a trial: off unless the file says otherwise
    settings.save(path)
    assert json.loads(path.read_text(encoding="utf-8"))["look"] == "winui3"  # written back under the new name
    path.write_text('{"look": "toolbox", "acrylic": true}', encoding="utf-8")
    kept = st.CSettings.load(path)
    assert kept.look == "toolbox" and kept.acrylic is True
    path.write_text('{"look": "one of a later version"}', encoding="utf-8")
    assert st.CSettings.load(path).look == "one of a later version"  # kept; it draws as the Toolbox's


def test_a_cut_short_settings_file_is_set_aside_and_a_bom_reads(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_bytes(b'{"theme": "dark", "work')  # a crash in the middle of an earlier save
    s = st.CSettings.load(path)
    assert s.theme == "system" and not path.exists()
    assert [p.name.startswith(f"{st.SETTINGS_FILE}.unreadable-") for p in tmp_path.iterdir()] == [True]
    path.write_bytes(b'\xef\xbb\xbf{"theme": "dark"}')  # saved by an editor that writes a byte order mark
    assert st.CSettings.load(path).theme == "dark"


def test_a_value_of_another_kind_in_the_file_is_left_at_its_default(tmp_path, monkeypatch):
    """A file edited by hand: ``"apps": null`` stopped the window at its first ``settings.apps.get``."""
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text('{"apps": null, "layout": [], "hardware": "no", "theme": "dark", "more": 1}', encoding="utf-8")
    s = st.CSettings.load(path)
    assert (s.apps, s.value("layout"), s.hardware, s.theme) == ({}, {}, True, "dark")


def test_a_file_saved_before_the_own_window_became_the_default_is_migrated_once(tmp_path, monkeypatch):
    """The Settings window stored every switch, so a file saved before 2026-12-16 holds ``own_window`` False as a
    choice. The first load turns it on and marks the file's version; a later choice, saved with the mark, is kept."""
    monkeypatch.setattr(st, "detect", dict)
    path = tmp_path / st.SETTINGS_FILE
    path.write_text(
        '{"view_switches": {"own_window": false, "vsync_off": true, "still_frame": false}}', encoding="utf-8"
    )
    migrated = st.CSettings.load(path)
    assert migrated.view_switches == {"own_window": True, "vsync_off": True, "still_frame": False}
    assert migrated.format == steps.CURRENT
    migrated.view_switches = {**migrated.view_switches, "own_window": False}  # the person turns it off again
    migrated.save(path)
    assert st.CSettings.load(path).view_switches["own_window"] is False
    path.write_text('{"theme": "dark"}', encoding="utf-8")  # no switches stored: the default stands, the mark is set
    fresh = st.CSettings.load(path)
    assert fresh.view_switches == {} and fresh.format == steps.CURRENT


def test_a_folder_that_cannot_be_listed_is_no_candidate(tmp_path, monkeypatch):
    """A games folder of another user (or a drive without a disc) raised out of the search, and the window with it."""
    (tmp_path / "Anno 1404").mkdir()
    (tmp_path / "Other").mkdir()
    assert st.anno_folders(tmp_path) == [tmp_path / "Anno 1404"]
    assert st.anno_folders(tmp_path / "absent") == []

    def denied(_self):
        raise PermissionError("access is denied")

    monkeypatch.setattr(Path, "iterdir", denied)
    monkeypatch.setattr(st, "registry_installs", list)
    assert st.anno_folders(tmp_path) == [] and st.candidates() == []


def test_the_settings_are_saved_whole_or_not_at_all(tmp_path, monkeypatch):
    path = tmp_path / st.SETTINGS_FILE
    st.CSettings(theme="dark").save(path)

    def full(_fd):
        raise OSError("the disk is full")

    monkeypatch.setattr(os, "fsync", full)  # the new copy fails before it is complete on disk
    with pytest.raises(OSError):
        st.CSettings(theme="light").save(path)
    assert '"theme": "dark"' in path.read_text(encoding="utf-8") and [p.name for p in tmp_path.iterdir()] == [path.name]


def test_the_projects_and_the_ui_editors_files_are_saved_whole_or_not_at_all(tmp_path, monkeypatch):
    from annotoolbox.suite.project.project import CProject
    from annotoolbox.uiengine.viewmodels import CFieldNames, CSamples

    project, names, samples = (
        CProject(tmp_path / "p", mod_id="m"),
        CFieldNames(tmp_path / "n.json"),
        CSamples(tmp_path / "s.json"),
    )
    names.set(1, "A.b")
    samples.m_values["k"] = 1
    before = {}
    for item, path in ((project, tmp_path / "p" / "project.json"), (names, names.m_path), (samples, samples.m_path)):
        item.save()
        before[path] = path.read_bytes()

    def full(_fd):
        raise OSError("the disk is full")

    monkeypatch.setattr(os, "fsync", full)
    project.name, names.m_names[1], samples.m_values["k"] = "other", "C.d", 2
    for item in (project, names, samples):
        with pytest.raises(OSError):
            item.save()
    assert all(path.read_bytes() == data for path, data in before.items())


def test_the_look_for_the_games_is_made_once_a_day_and_when_asked(tmp_path, monkeypatch):
    """Few people have every game: the look over the registry and the drives ran at every start of every app."""
    from datetime import date

    looks: list[int] = []
    found: dict[str, str] = {}
    monkeypatch.setattr(st, "detect", lambda: looks.append(1) or dict(found))
    path, day = tmp_path / st.SETTINGS_FILE, date(2026, 11, 17)
    first = st.CSettings.load(path, day)
    assert looks == [1] and first.last_game_scan == "2026-11-17" and first.anno1800 == ""
    first.save(path)
    found["anno1800"] = "D:/Anno 1800"  # installed meanwhile
    assert st.CSettings.load(path, day).anno1800 == "" and looks == [1]  # the same day: no second look
    asked = st.CSettings.load(path, day)
    asked.find_games()  # the setup page: now
    assert asked.anno1800 == "D:/Anno 1800" and looks == [1, 1]
    assert st.CSettings.load(path, date(2026, 11, 18)).anno1800 == "D:/Anno 1800" and looks == [1, 1, 1]
    full = st.CSettings(mods="m", **dict.fromkeys(st.installs.GAMES, "x"))
    full.find_games()
    assert looks == [1, 1, 1]  # nothing unset: nothing to look for
