"""Home (suite/shell/homepage.py, folderrow.py): each game's state, the folder row that sets a folder, the search for the
installed games, the first-run state, the recent projects, the hint line, the grouped cards, and the shell that opens on
Home at a first start."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QFileDialog, QLabel

from annotoolbox.infra.i18n import tr
from annotoolbox.othergames import installs
from annotoolbox.suite import settings as settings_module
from annotoolbox.suite.apps.extspecs import SAppSpec
from annotoolbox.suite.project import project
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import folderrow, homepage, navrail, setuppage, shell

APP = SAppSpec("one", "One", "app_islands", "", lambda _s: QLabel())


def install(root: Path, key: str) -> str:
    """A folder the settings take for game ``key``'s installation (its executable, and what else it needs)."""
    game = installs.GAMES[key]
    for name in (game.exes[0], *game.needs):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(b"x")
    return str(root)


@pytest.fixture
def nothing_found(monkeypatch):
    """The search over the machine's drives finds nothing unless a test says what it finds."""
    found: dict[str, str] = {}
    monkeypatch.setattr(settings_module, "detect", lambda: dict(found))
    return found


def home(settings, apps=(APP,)):
    return homepage.CHomePage(list(apps), {}, settings)


def test_home_shows_each_games_state_in_the_order_of_the_games(qt, tmp_path, nothing_found):
    s = CSettings(
        workspace=str(tmp_path), anno117=install(tmp_path / "117", "anno117"), anno1800=str(tmp_path / "gone")
    )
    page = home(s)
    assert list(page.m_folders.m_rows) == list(installs.GAMES)
    states = page.m_folders.states()
    assert states["anno117"] == tr("settings.folder_found")
    assert states["anno1800"] == tr("settings.folder_not_found")
    assert states["anno2205"] == tr("settings.folder_not_set")
    assert page.m_folders.m_rows["anno1800"].m_state.toolTip()  # the reason: what the finder looked for


def test_a_folder_typed_or_picked_on_home_is_set_and_said(qt, tmp_path, nothing_found, monkeypatch):
    s = CSettings(workspace=str(tmp_path))
    page = home(s)
    said = []
    page.settings_changed.connect(lambda: said.append(True))
    row = page.m_folders.m_rows["anno2070"]
    row.m_edit.setText(install(tmp_path / "2070", "anno2070"))
    row.m_edit.editingFinished.emit()
    assert s.anno2070 == str(tmp_path / "2070") and said == [True]
    assert row.m_state.text() == tr("settings.folder_found")
    picked = install(tmp_path / "117", "anno117")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: picked))
    page.m_folders.m_rows["anno117"].m_pick.click()
    assert s.anno117 == picked and len(said) == 2


def test_find_installed_games_fills_the_games_not_set_and_says_what_it_found(qt, tmp_path, nothing_found):
    mine = install(tmp_path / "mine", "anno1800")
    s = CSettings(workspace=str(tmp_path), anno1800=mine)  # set by hand: the search leaves it
    page = home(s)
    nothing_found.update({"anno117": install(tmp_path / "117", "anno117"), "anno1800": str(tmp_path / "other")})
    said = []
    page.settings_changed.connect(lambda: said.append(True))
    page.m_folders.m_find.click()
    assert s.anno117 == str(tmp_path / "117") and s.anno1800 == mine
    assert page.m_folders.m_rows["anno117"].m_edit.text() == s.anno117 and said == [True]
    assert not page.m_folders.m_result.isHidden() and "Anno 117" in page.m_folders.m_result.text()
    s.last_game_scan = ""
    page.m_folders.m_find.click()  # nothing new now
    assert page.m_folders.m_result.text() == tr("home.found_none")


def test_the_first_run_state_is_no_game_set_up_and_home_then_leads_with_the_games(qt, tmp_path, nothing_found):
    s = CSettings(workspace=str(tmp_path), anno1800=str(tmp_path / "gone"))  # set, but not an installation
    assert homepage.is_first_run(s)
    page = home(s)
    assert page.m_games_title.text() == tr("home.games_first_run")
    assert page.m_game.text() == tr("home.no_game_yet")  # not a pointer at a menu
    s.anno117 = install(tmp_path / "117", "anno117")
    page.refresh()
    assert not homepage.is_first_run(s) and page.m_games_title.text() == tr("home.games_title")


def test_the_recent_projects_are_the_last_ones_used_that_are_still_there(qt, tmp_path, nothing_found):
    folders = []
    for name in ("a", "b", "c"):
        folder = tmp_path / name
        folder.mkdir()
        (folder / project.FILE).write_text("{}", encoding="utf-8")
        folders.append(folder)
    s = CSettings(workspace=str(tmp_path / "ws"))
    for folder in folders:
        project.remember(s, folder)
    (folders[1] / project.FILE).unlink()  # gone
    project.remember(s, folders[0])  # used again: now the newest
    assert homepage.recent_projects(s) == [folders[0].resolve(), folders[2].resolve()]
    assert homepage.recent_projects(s, limit=1) == [folders[0].resolve()]
    page = home(s)
    picked = []
    page.project_picked.connect(picked.append)
    buttons = [page.m_recent_box.itemAt(k).widget() for k in range(page.m_recent_box.count())]
    assert [button.text() for button in buttons] == ["a", "c"]
    buttons[0].click()
    assert picked == [str(folders[0].resolve())]


def test_without_recent_projects_home_says_where_they_come_from(qt, tmp_path, nothing_found):
    page = home(CSettings(workspace=str(tmp_path)))
    assert page.m_recent_box.count() == 1
    assert page.m_recent_box.itemAt(0).widget().text() == tr("home.recent_none")


def test_one_hint_line_names_the_command_palette_and_go_to(qt, tmp_path, nothing_found):
    text = home(CSettings(workspace=str(tmp_path))).m_keys_hint.text()
    assert "Ctrl+Shift+P" in text and "Ctrl+P" in text


def test_the_cards_are_grouped_by_task_and_every_app_has_one(qt, tmp_path, nothing_found):
    specs = [SAppSpec(key, key, "app_islands", "", lambda _s: QLabel()) for key in ("models", "islands", "mods", "x")]
    assert [(title, [a.key for a in found]) for title, found in homepage.grouped(specs)] == [
        ("home.group_edit", ["islands"]),
        ("home.group_models", ["models"]),
        ("home.group_mods", ["mods"]),
        (homepage.MORE, ["x"]),
    ]
    page = home(CSettings(workspace=str(tmp_path)), specs)
    assert set(page.m_cards) == {"models", "islands", "mods", "x"}


def test_a_folder_row_without_a_game_shows_no_state_and_says_what_it_picked(qt):
    row = folderrow.CFolderRow("mods", "Mods folder", "D:/x")
    said = []
    row.changed.connect(lambda key, text: said.append((key, text)))
    assert row.m_state.isHidden() and row.m_edit.accessibleName() == "Mods folder"
    row.m_edit.setText("  E:/y ")
    row.m_edit.editingFinished.emit()
    assert said == [("mods", "E:/y")]  # typing alone says nothing; leaving the field does


def test_the_games_limit_and_the_hidden_search_of_a_window_that_applies_nothing_at_once(qt, tmp_path):
    rows = folderrow.CGameFolders(CSettings(workspace=str(tmp_path)), keys=("anno2070", "anno117"), is_live=False)
    assert list(rows.m_rows) == ["anno117", "anno2070"] and rows.m_find.isHidden()


def test_the_setup_page_no_longer_asks_for_the_game_folders_and_links_the_guide(qt, tmp_path, monkeypatch):
    from annotoolbox.suite.update import updates

    monkeypatch.setattr(updates, "enabled", lambda: True)
    s = CSettings(workspace=str(tmp_path))
    dialog = setuppage.CSetupDialog(None, s)
    assert dialog.choices().folders == {} and not hasattr(dialog, "m_edits")
    texts = [label.text() for label in dialog.findChildren(QLabel)]
    link = next(text for text in texts if tr("settings.live_link_guide_link") in text)
    assert setuppage.guide_url() in link and tr("settings.live_link_guide_link") in link
    assert not any(setuppage.GUIDE in text.replace(setuppage.guide_url(), "") for text in texts)  # no bare repo path


def test_the_first_start_opens_on_home_but_an_app_asked_for_or_run_alone_stays(qt):
    assert shell.opens_on_home(None, None, is_single=False, is_first=True)
    assert shell.opens_on_home(navrail.HOME, None, is_single=False, is_first=False)
    assert not shell.opens_on_home("one", None, is_single=False, is_first=False)
    assert not shell.opens_on_home(None, "one", is_single=False, is_first=True)  # --app one
    assert not shell.opens_on_home(None, None, is_single=True, is_first=True)


def test_the_program_lands_on_homes_first_run_state_at_its_first_start(qt, tmp_path, nothing_found, monkeypatch):
    from PySide6.QtWidgets import QApplication

    from annotoolbox.render import shaderstart

    got = []
    monkeypatch.setattr(shaderstart, "on_start", lambda *a, **k: None)
    monkeypatch.setattr(setuppage, "first_start", lambda window, *a, **k: got.append(window) or False)
    monkeypatch.setattr(QApplication, "exec", lambda self: 0)
    monkeypatch.setattr(shell, "attach_cache", lambda *a, **k: None)  # no start-up work of the kept data
    monkeypatch.setattr(shell.shadercleanup, "attach", lambda *a, **k: None)
    assert shell.run([APP], settings_path=tmp_path / "none.json") == 0  # no settings file yet
    window = got[0]
    assert window.m_current == navrail.HOME and window.m_stack.currentWidget() is window.m_home
    assert window.m_home.m_games_title.text() == tr("home.games_first_run")
    window.close()


def test_the_rails_buttons_have_one_width_and_draw_their_content_at_the_left(qt, tmp_path):
    s = CSettings(workspace=str(tmp_path))
    names = ("Short", "A much longer name")
    window = shell.CSuiteWindow(
        [SAppSpec(n, n, "app_islands", "", lambda _s: QLabel()) for n in names], s, tmp_path / "s.json"
    )
    window.show()
    bar = window.m_switcher
    buttons = [bar.widgetForAction(a) for a in window.m_switch_actions.values()]
    assert len({button.width() for button in buttons}) == 1  # the same left edge for every icon
    assert all(button.minimumWidth() >= button.sizeHint().width() for button in buttons)
    assert window.m_rail.painter is not None
    wide = bar.widgetForAction(window.m_rail.home).minimumWidth()
    window.m_rail.collapse.setChecked(True)  # icons only: narrower again
    assert bar.widgetForAction(window.m_rail.home).minimumWidth() < wide
    window.close()
