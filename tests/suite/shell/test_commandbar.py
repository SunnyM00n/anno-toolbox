"""The command bar (suite/shell/commandbar): which commands it shows, and that the shell fills it for the front app."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QLabel, QMainWindow
from tests.sources.sourcesfakes import asset_game

from annotoolbox.suite.apps.extspecs import SAppSpec
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import commandbar, commands, shell


def command(command_id: str, keys: str = "", bar: int = 0, app: str = "x", run=lambda: None):
    return commands.SCommand(command_id, app=app, literal=command_id, keys=tuple(keys.split()), bar=bar, run=run)


def test_placed_commands_come_first_then_the_basic_keys_in_their_order_and_the_rest_stay_out():
    found = [
        command("save", "Ctrl+S"),
        command("undo", "Ctrl+Z"),
        command("other", "Ctrl+K"),
        command("late", bar=2),
        command("early", bar=1),
        command("open", "Ctrl+O"),
        command("no-run", "Ctrl+N", run=None),
        command("global", "Ctrl+E", app=""),
    ]
    assert [each.id for each in commandbar.primary(found)] == ["early", "late", "open", "save", "undo"]


def test_the_bar_is_limited_and_one_command_takes_one_place():
    found = [command(f"c{number}", bar=number + 1) for number in range(15)] + [command("save", "Ctrl+S", bar=1)]
    shown = commandbar.primary(found)
    assert len(shown) == commandbar.LIMIT and [each.id for each in shown].count("save") <= 1


def test_the_bar_runs_a_command_follows_its_enabled_state_and_hides_when_empty(qt):
    ran, enabled = [], [True]
    bar = commandbar.CCommandBar()
    assert bar.isHidden()
    bar.set_commands([command("save", "Ctrl+S", run=lambda: ran.append(1))])
    save = bar.m_commands[0]
    object.__setattr__(save, "enabled_when", lambda: enabled[0])
    bar.refresh()
    (action,) = bar.actions()
    assert not bar.isHidden() and action.isEnabled() and action.toolTip() == "save (Ctrl+S)"
    action.trigger()
    assert ran == [1]
    enabled[0] = False
    bar.refresh()
    assert not action.isEnabled()
    bar.set_commands([])
    assert bar.isHidden() and not bar.m_timer.isActive()


class _AppWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.saved: list[int] = []
        menu = self.menuBar().addMenu("&File")
        action = QAction("Save", self)
        action.setShortcut(QKeySequence("Ctrl+S"))
        action.triggered.connect(lambda: self.saved.append(1))
        menu.addAction(action)


@pytest.fixture
def settings(tmp_path):
    s = CSettings(anno117=str(asset_game(tmp_path / "117")), workspace=str(tmp_path / "ws"))
    path = tmp_path / "settings.json"
    s.save(path)
    return s, path


def test_the_window_shows_the_front_apps_basics_and_none_on_home(qt, settings):
    specs = [
        SAppSpec("doc", "Doc", "app_assets", "", lambda _s: _AppWindow()),
        SAppSpec("plain", "Plain", "app_islands", "", lambda _s: QLabel()),
    ]
    window = shell.CSuiteWindow(specs, *settings)
    window.show_app("doc")
    bar = window.m_command_bar
    assert not bar.isHidden() and [action.text() for action in bar.actions()] == ["Save"]
    bar.actions()[0].trigger()
    assert window.m_pages["doc"].saved == [1]
    window.show_app("plain")
    assert bar.isHidden()
    window.m_rail.home.trigger()
    assert bar.isHidden()
