"""The UI app holds the Phoenix editor and the Flash editor as two pages of one window, and one project part."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QMainWindow
from tests.uiedit.uieditfakes import page_kinds

from annotoolbox.suite import apps, buildout
from annotoolbox.suite.settings import CSettings
from annotoolbox.uiedit import uihost
from annotoolbox.uiengine import projectpart
from annotoolbox.uimodel import sources


class FakeWindow(QMainWindow):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.name, self.opened = name, []
        self.setWindowTitle(name)

    def open_game(self, game: str, *_rest) -> None:
        self.opened.append(game)


@pytest.fixture
def host():
    QApplication.instance() or QApplication([])
    made: dict[str, FakeWindow] = {}

    def maker(kind: str):
        return lambda: made.setdefault(kind, FakeWindow(kind))

    makers = {sources.PHOENIX: maker(sources.PHOENIX), sources.FLASH: maker(sources.FLASH)}
    window = uihost.CUiHost(CSettings(), page_kinds(makers))
    window.made = made
    return window


def test_a_game_opens_in_the_page_of_its_kind(host):
    host.open_game("anno1800")
    assert host.m_current == sources.PHOENIX and host.made[sources.PHOENIX].opened == ["anno1800"]
    assert sources.FLASH not in host.made  # a page is made when first shown
    host.open_game("anno2205")
    assert host.m_current == sources.FLASH and host.windowTitle() == sources.FLASH
    assert host.m_stack.currentWidget() is host.made[sources.FLASH]
    assert host.m_buttons[sources.FLASH].isChecked()


def test_the_page_last_open_comes_back(host):
    host.open_game("anno2205")
    assert host.settings.apps["ui"]["kind"] == sources.FLASH
    host.m_pages.clear()
    host.show_last()
    assert host.m_current == sources.FLASH
    host.settings.apps["ui"] = {"kind": sources.PHOENIX, "game": "anno117"}
    host.show_last()
    assert host.m_current == sources.PHOENIX and host.made[sources.PHOENIX].opened[-1] == "anno117"


def test_closing_asks_every_page(host):
    host.show_kind(sources.PHOENIX)
    host.show_kind(sources.FLASH)
    host.made[sources.FLASH].closeEvent = lambda event: event.ignore()
    assert host.close() is False


def test_one_part_covers_both_editors(tmp_path):
    from annotoolbox.flashui import projectpart as flash
    from annotoolbox.suite.project import CProject

    assert projectpart.UI_PART.key == "ui"
    flash_project = CProject(tmp_path / "flash", mod_id="mine", game="anno2205")
    assert not projectpart.UI_PART.has_work(flash_project)
    flash.edit_file(flash_project).parent.mkdir(parents=True)
    flash.edit_file(flash_project).write_text(
        '{"format": 1, "game": "anno2205", "files": {"data/ui/x.png": "x"}}', "utf-8"
    )
    assert projectpart.UI_PART.has_work(flash_project)
    phoenix_project = CProject(tmp_path / "phoenix", mod_id="mine", game="anno117")
    assert not projectpart.UI_PART.has_work(phoenix_project)
    projectpart.save_file(phoenix_project, "anno117", "data/ui/a.xml", b"a")
    assert projectpart.UI_PART.has_work(phoenix_project)
    assert buildout.read_all(projectpart.UI_PART.render(phoenix_project, None, lambda _m: None)) == {
        "data/ui/a.xml": b"a"
    }


def test_a_page_that_refuses_to_close_leaves_the_page_in_front_shown(host):
    host.open_game("anno1800")
    host.open_game("anno2205")
    host.show_kind(sources.PHOENIX)
    host.made[sources.FLASH].closeEvent = lambda event: event.ignore()  # unsaved work
    assert host.close() is False
    assert not host.made[sources.PHOENIX].isHidden()


def test_the_suite_reads_the_pages_and_the_open_game_of_the_ui_host(host):
    from types import SimpleNamespace

    page = host.show_kind(sources.PHOENIX)
    page.game = SimpleNamespace(m_key="anno117", may_leave=None)
    page.may_leave = lambda: False
    assert apps._ui_may_leave(host, "anno117") is True  # that game is open already
    assert apps._ui_may_leave(host, "anno1800") is False  # leaving it asks the page
    apps._ui_open(host, "anno117")
    assert page.opened == []  # the page is on the game: nothing to open
    apps._ui_open(host, "anno1800")
    assert page.opened == ["anno1800"]
    said = []
    page.statusBar().showMessage = said.append
    apps.APP_GAMES["ui"].say(host, "hello")
    assert said == ["hello"]


def test_the_ui_host_tells_the_suite_the_game_of_its_phoenix_page(host):
    from annotoolbox.uiedit import uiwindow

    game = object.__new__(uiwindow._CGame)  # the Phoenix page's open game, as the window holds it
    game.m_key = "anno117"
    host.show_kind(sources.PHOENIX).game = game
    assert host.game() == "anno117"


def test_the_suite_reads_the_text_apps_game_by_its_key():
    from types import SimpleNamespace

    assert apps.APP_GAMES["texts"].current(SimpleNamespace(m_key="anno1800")) == "anno1800"  # as textwindow's page


def test_a_game_two_kinds_take_goes_to_the_first_and_stays_on_a_front_page_that_takes_it():
    kinds = apps._ui_kinds()
    assert [kind.key for kind in kinds] == [sources.PHOENIX, sources.FLASH, sources.OLD]
    assert uihost.kind_of(kinds, "anno1404") == sources.PHOENIX and uihost.kind_of(kinds, "anno2070") == sources.OLD
    assert uihost.kind_of(kinds, "anno9999") == sources.PHOENIX  # no kind takes it: the first
    assert apps._app_games("ui") == ("anno117", "anno1800", "anno1404", "anno1701", "anno2205", "anno2070")


def test_the_page_kinds_are_derived_from_the_registered_sources(monkeypatch):
    sources.reset()
    shells = []
    sources.register_source(
        sources.SUiSource("fake", "label.id", "tip.id", ("anno117",), lambda shell: shells.append(shell) or "page",
                          setting="game", default_game="anno117", does_take_game=False)
    )  # fmt: skip
    (kind,) = uihost.page_kinds("the shell")
    assert (kind.key, kind.label, kind.tip, kind.games) == ("fake", "label.id", "tip.id", ("anno117",))
    assert (kind.setting, kind.default_game, kind.does_take_game) == ("game", "anno117", False)
    assert kind.make() == "page" and shells == ["the shell"]
    sources.reset()
    assert uihost.page_kinds() == ()


def test_the_composition_registers_the_three_sources_again_without_doubling_them():
    apps._ui_kinds()
    apps._ui_kinds()
    assert [source.key for source in sources.sources()] == [sources.PHOENIX, sources.FLASH, sources.OLD]


def test_the_old_interface_opens_the_game_kept_for_it():
    QApplication.instance() or QApplication([])
    made = FakeWindow("old")
    host = uihost.CUiHost(CSettings(), page_kinds({sources.OLD: lambda: made}))
    host.settings.apps["ui"] = {"kind": sources.OLD}
    host.show_last()
    host.settings.apps["ui"] = {"kind": sources.OLD, "old": "anno1701"}
    host.show_last()
    assert made.opened == ["anno2070", "anno1701"]


def test_what_the_suite_remembers_of_a_ui_game_names_its_page_and_game():
    for game, expected in (
        ("anno117", {"kind": sources.PHOENIX, "game": "anno117"}),
        ("anno2205", {"kind": sources.FLASH}),
        ("anno2070", {"kind": sources.OLD, "old": "anno2070"}),
    ):
        state: dict = {}
        apps._ui_remember(state, game)
        assert state == expected
