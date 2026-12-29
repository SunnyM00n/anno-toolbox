"""``suite.widgets.gamefolder``: a game's folder that is not set or not found is an InfoBar with "Set folder…", and the
action opens the Settings window on Games and folders; the open of ``gameopen`` and a background job's error use it."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMainWindow
from tests.suite.widgets.toolboxfakes import FakeToolbox, seat

from annotoolbox.infra.i18n import tr
from annotoolbox.sources import gametree
from annotoolbox.suite.background import CBackground
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import settingsdialog
from annotoolbox.suite.widgets import gamefolder, gameopen


class Page(QMainWindow):
    """An app's window: a status bar and nothing else."""


def test_the_folder_of_a_game_is_unset_missing_or_fine(tmp_path: Path):
    assert gamefolder.problem(CSettings(anno117=""), "anno117") == gamefolder.UNSET
    assert gamefolder.problem(CSettings(anno117="   "), "anno117") == gamefolder.UNSET
    assert gamefolder.problem(CSettings(anno117=str(tmp_path / "gone")), "anno117") == gamefolder.MISSING
    assert gamefolder.problem(CSettings(anno117=str(tmp_path)), "anno117") == ""


def test_the_settings_page_is_the_one_the_settings_window_names():
    assert gamefolder.GAMES_PAGE == settingsdialog.GAMES


def test_an_unset_folder_is_a_bar_naming_the_game_with_its_action(qt):
    settings = CSettings(anno117="")
    toolbox = FakeToolbox(settings)
    page = seat(Page(), toolbox)
    assert gamefolder.report(page, settings, "anno117")
    note = toolbox.bar(gamefolder.note_key("anno117"))
    assert note is not None and note.severity == "warning"
    assert note.text == tr("gamefolder.not_set", game="Anno 117") and "anno117" not in note.text
    assert note.action == tr("gamefolder.set") and note.on_action is not None


def test_a_missing_folder_names_the_game_and_the_folder(qt, tmp_path: Path):
    settings = CSettings(anno2070=str(tmp_path / "gone"))
    toolbox = FakeToolbox(settings)
    gamefolder.report(seat(Page(), toolbox), settings, "anno2070")
    note = toolbox.bar(gamefolder.note_key("anno2070"))
    assert note is not None and "Anno 2070" in note.text and str(tmp_path / "gone") in note.text


def test_a_fine_folder_posts_nothing(qt, tmp_path: Path):
    settings = CSettings(anno117=str(tmp_path))
    toolbox = FakeToolbox(settings)
    assert not gamefolder.report(seat(Page(), toolbox), settings, "anno117")
    assert toolbox.m_notices.bars() == []


def test_the_action_opens_the_games_page_and_takes_the_bar_away_and_retries_once_the_folder_is_set(qt, tmp_path: Path):
    settings = CSettings(anno117="")
    toolbox = FakeToolbox(settings, {"anno117": str(tmp_path)})
    retried: list[str] = []
    gamefolder.report(seat(Page(), toolbox), settings, "anno117", lambda: retried.append("again"))
    toolbox.bar(gamefolder.note_key("anno117")).on_action()
    assert toolbox.opened == [settingsdialog.GAMES]
    assert toolbox.bar(gamefolder.note_key("anno117")) is None and retried == ["again"]


def test_a_settings_window_that_leaves_the_folder_unset_keeps_the_bar_and_does_not_retry(qt):
    settings = CSettings(anno117="")
    toolbox = FakeToolbox(settings)
    retried: list[str] = []
    gamefolder.report(seat(Page(), toolbox), settings, "anno117", lambda: retried.append("again"))
    toolbox.bar(gamefolder.note_key("anno117")).on_action()
    assert toolbox.bar(gamefolder.note_key("anno117")) is not None and retried == []


def test_without_a_toolbox_window_the_status_bar_says_it(qt):
    page = Page()
    assert gamefolder.report(page, CSettings(anno117=""), "anno117")
    assert page.statusBar().currentMessage() == tr("gamefolder.not_set", game="Anno 117")


def test_the_error_of_a_background_job_is_told_only_when_it_is_about_a_folder(qt):
    settings = CSettings(anno117="")
    toolbox = FakeToolbox(settings)
    page = seat(Page(), toolbox)
    assert not gamefolder.report_error(page, settings, ValueError("other"))
    assert toolbox.m_notices.bars() == []
    assert gamefolder.report_error(page, settings, gametree.CGameFolderError("anno117", "text"))
    assert toolbox.bar(gamefolder.note_key("anno117")) is not None


def test_a_folder_error_for_a_folder_that_is_fine_now_keeps_its_own_text_in_the_status_bar(qt, tmp_path: Path):
    page = Page()
    assert gamefolder.report_error(page, CSettings(anno117=str(tmp_path)), gametree.CGameFolderError("anno117", "own"))
    assert page.statusBar().currentMessage() == "own"


def test_gameopen_without_a_folder_posts_the_bar_and_the_action_opens_the_game(qt, tmp_path: Path, monkeypatch):
    opened: list[str] = []
    monkeypatch.setattr(gametree, "open_game", lambda key, _folder, _cache, texture_intake=None: opened.append(key))
    settings = CSettings(workspace=str(tmp_path), anno2070="")
    toolbox = FakeToolbox(settings, {"anno2070": str(tmp_path)})
    page = seat(Page(), toolbox)
    assert not gameopen.open_installed(page, settings, "anno2070", CBackground(None), then=lambda _t: None)
    note = toolbox.bar(gamefolder.note_key("anno2070"))
    assert note is not None and note.text == tr("gamefolder.not_set", game="Anno 2070") and opened == []
    note.on_action()
    assert toolbox.opened == [settingsdialog.GAMES]
