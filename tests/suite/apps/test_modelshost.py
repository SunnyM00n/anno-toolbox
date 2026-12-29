"""The Models app, offscreen (docs/apps/models.md): one page holding the Viewer, the object builder and the
particle editor as three modes; the older app keys, the links of the other apps and the settings of an older file still
lead to the right mode."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication
from tests.objbuild.objbuildfakes import HOUSE_CFG as HOUSE
from tests.objbuild.objbuildfakes import objbuild_game as object_game  # noqa: F401

from annotoolbox.sources import gametree
from annotoolbox.suite.apps import apps, modelshost, modelsmodes
from annotoolbox.suite.link import links
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import shell

A = "anno117"


def settle(*pages) -> None:
    """Wait for the games the pages open in the background, then let their results reach the windows."""
    for page in pages:
        page.m_background.join()
    QApplication.processEvents()


def models_window(tmp_path, **folders) -> shell.CSuiteWindow:
    settings = CSettings(workspace=str(tmp_path / "ws"), **folders)
    specs = [app for app in apps.available() if app.key == "models"]
    return shell.CSuiteWindow(specs, settings, tmp_path / "settings.json")


def test_the_app_opens_each_mode_in_its_own_window_and_keeps_the_one_it_was_left_on(qt, tmp_path):
    window = models_window(tmp_path)
    host = window.show_app("models")
    assert (host.m_current, host.m_tabs.count()) == ("view", 3)  # the Viewer at the first start
    seen = {}
    for mode in modelsmodes.MODES:
        page = host.show_mode(mode.key)
        seen[mode.key] = type(page).__name__
        assert host.m_stack.currentWidget() is page and host.m_tabs.currentIndex() == modelsmodes.MODES.index(mode)
        assert host.menu_window() is page and window.m_settings.apps["models"]["mode"] == mode.key
    assert seen == {"view": "CViewerWindow", "objects": "CObjectWindow", "particles": "CParticleWindow"}
    host.m_tabs.setCurrentIndex(0)  # a click on the first tab
    assert host.m_current == "view" and host.m_stack.currentWidget() is host.m_pages["view"]
    window.m_settings.apps["models"]["mode"] = "particles"
    again = shell.CSuiteWindow(
        [app for app in apps.available() if app.key == "models"], window.m_settings, tmp_path / "s.json"
    )
    assert again.show_app("models").m_current == "particles"  # the mode the page was left on
    window.close()
    again.close()


def test_the_older_app_keys_bring_the_models_app_to_the_front_on_their_mode(qt, tmp_path):
    window = models_window(tmp_path)
    for old, mode in (("objects", "objects"), ("particles", "particles"), ("viewer", "view")):
        page = window.show_app(old)
        assert (window.m_current, page.m_current) == ("models", mode)
        assert window.resolve(old) == ("models", mode)
    assert window.show_app("models").m_current == "view"  # the app's own key keeps the mode it is on
    assert window.show_app("nothing") is None and window.resolve("nothing") == ("nothing", "")
    window.close()


def test_the_run_takes_an_older_key_for_the_app_and_refuses_an_unknown_one(qt, capsys):
    specs = [app for app in apps.available() if app.key == "models"]
    assert shell.aliases_of(specs) == {"viewer": ("models", "view"), "objects": ("models", "objects"),
                                       "particles": ("models", "particles")}  # fmt: skip
    assert shell.run(specs, start="nowhere") == 2 and "no app 'nowhere'" in capsys.readouterr().err


def test_the_links_of_the_other_apps_show_the_file_in_the_mode_that_answers(qt, tmp_path, monkeypatch):
    window = models_window(tmp_path)
    host = window.show_app("models")
    for mode in ("objects", "particles"):
        host.show_mode(mode)
    asked = []
    monkeypatch.setattr(type(host.page_of("view")), "open_file", lambda self, game, path: asked.append(("view", path)))
    monkeypatch.setattr(
        type(host.page_of("objects")), "open_file", lambda self, game, path: asked.append(("objects", path))
    )
    monkeypatch.setattr(
        type(host.page_of("particles")),
        "open_effect",
        lambda self, game, path, model: asked.append(("particles", path)),
    )
    assert links.view_file(A, "a.rdm") and host.m_current == "view"
    assert links.follow(links.EDIT_OBJECT, A, "b.cfg") and host.m_current == "objects"
    assert links.follow(links.EDIT_EFFECT, A, "c.rdp", "") and host.m_current == "particles"
    assert asked == [("view", "a.rdm"), ("objects", "b.cfg"), ("particles", "c.rdp")]
    window.close()


def test_the_command_line_ask_opens_in_the_mode_of_the_key_it_used(qt, object_game, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(gametree, "open_game", lambda _key, _folder, _index: object_game)
    window = models_window(tmp_path, anno117=str(tmp_path / "117"))
    (tmp_path / "117").mkdir(exist_ok=True)
    window.m_opening = ("models", (A, HOUSE))  # what ``viewer anno117 <path>`` or ``objects ...`` asks
    host = window.show_app("objects")
    page = host.page_of("objects")
    settle(page)
    assert host.m_current == "objects" and page.m_tree is object_game
    assert "view" not in host.m_pages  # the other modes are made when first shown
    window.close()


def test_a_game_picked_in_one_mode_is_followed_by_the_others_and_unsaved_work_asks_once(
    qt,
    object_game,  # noqa: F811
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(gametree, "open_game", lambda _key, _folder, _index: object_game)
    (tmp_path / "117").mkdir(exist_ok=True)
    window = models_window(tmp_path, anno117=str(tmp_path / "117"))
    host = window.show_app("models")
    viewer, objects = host.page_of("view"), host.page_of("objects")
    asked = []
    objects.confirm_discard = lambda: asked.append(1) or False  # unsaved edits: Cancel
    viewer.open_game(A, is_waiting=True)
    assert asked == [1] and objects.m_tree is None and window.m_settings.game == ""  # nothing opened anywhere
    objects.confirm_discard = lambda: asked.append(2) or True
    viewer.open_game(A, is_waiting=True)
    settle(objects)
    assert asked == [1, 2] and objects.m_tree is object_game and window.m_settings.game == A
    assert host.game() == A
    window.close()


def test_the_front_mode_gives_its_menus_and_the_window_menu_lists_the_three_modes(qt, tmp_path):
    window = models_window(tmp_path)
    host = window.show_app("models")
    heard = []
    host.menus_changed.connect(lambda: heard.append(host.m_current))
    host.show_mode("objects")
    assert heard == ["objects"]
    texts = [a.text() for a in host.m_show_actions.values()]
    assert texts == ["Show View", "Show Objects", "Show Particles"]
    for key, page in host.m_pages.items():
        found = [
            a.text()
            for top in page.menuBar().actions()
            if top.text().replace("&", "") == "Window"
            for a in top.menu().actions()
        ]
        assert texts[0] in found, key  # every mode's Window menu lists them
    host.m_show_actions["particles"].trigger()
    assert host.m_current == "particles" and host.m_show_actions["particles"].isChecked()
    window.close()


def test_closing_asks_every_mode_and_a_cancel_keeps_the_window(qt, tmp_path):
    window = models_window(tmp_path)
    host = window.show_app("models")
    objects = host.show_mode("objects")
    objects.can_close = lambda: False  # unsaved edits, Cancel
    assert not host.can_close() and not window.may_close()
    del objects.can_close
    assert host.can_close() and window.may_close()
    window.close()


def test_every_command_of_the_old_view_rows_has_a_home_and_each_mode_has_one_bar_with_icons(qt, tmp_path):
    from PySide6.QtWidgets import QToolBar

    from annotoolbox.infra.i18n import tr
    from annotoolbox.suite.shell import centralmenu, commandbar

    window = models_window(tmp_path)
    host = window.show_app("models")
    # what each mode's second row held (Frame, Level of detail, Rendering) and where it is now: Frame on the one bar
    # and in View, the two submenus in View only
    old_row = {"view": ("common.menu.level_detail", "common.menu.rendering"), "objects": ("common.menu.level_detail",),
               "particles": ("common.menu.rendering",)}  # fmt: skip
    for mode in modelsmodes.MODES:
        page = host.show_mode(mode.key)
        assert not [bar for bar in page.findChildren(QToolBar) if bar.objectName().endswith("ViewBar")], mode.key
        found = centralmenu.adopt(page, "models")
        bar = commandbar.primary(found)
        assert [c.literal for c in bar if c.bar and c.icon] == [c.literal for c in bar if c.bar]  # placed: iconed
        frames = [c for c in bar if "F" in c.keys]
        assert len(frames) == 1 and frames[0].icon == "focus", mode.key  # Frame is on the bar once
        assert len([c for c in found if "F" in c.keys]) == 1  # and in the View menu once, not twice
        view = next(top.menu() for top in page.menuBar().actions() if top.text().replace("&", "") == "View")
        titles = [a.text().replace("&", "") for a in view.actions() if a.menu()]
        for key in old_row[mode.key]:
            assert titles.count(tr(key).replace("&", "")) == 1, (mode.key, key)  # the submenu stays in View, once


def test_the_mode_list_names_each_older_app_and_keeps_its_settings_key():
    assert [(mode.key, mode.state) for mode in modelsmodes.MODES] == [
        ("view", "viewer"), ("objects", "objects"), ("particles", "particles"),
    ]  # fmt: skip
    assert modelsmodes.mode_of({}) == "view" and modelsmodes.mode_of({"models": {"mode": "x"}}) == "view"
    assert modelsmodes.mode_of({"models": {"mode": "objects"}}) == "objects"
    assert modelsmodes.mode_of({"models": "not a record"}) == "view"
    assert modelsmodes.mode_by_key("nothing").key == "view"


def test_a_page_starts_on_the_selected_game_else_on_its_own_last_one():
    last = {"game": "anno1800", "file": "data/a.cfg"}
    assert modelsmodes.start_of(last, "anno117", True) == ("anno117", "")  # the file was the other game's
    assert modelsmodes.start_of({"game": "anno117", "file": "data/a.cfg"}, "anno117", True) == ("anno117", "data/a.cfg")
    assert modelsmodes.start_of(last, "anno117", False) == ("anno1800", "data/a.cfg")  # no folder: the page's own
    assert modelsmodes.start_of(last, "", True) == ("anno1800", "data/a.cfg")
    assert modelsmodes.start_of({}, "", False) == ("", "")


def test_the_game_side_covers_every_game_and_the_links_are_the_three_apps():
    assert set(modelshost.game_side().games()) == set(gametree.GAMES)
    assert set(modelshost.LINKS) == {links.VIEW_FILE, links.EXPORT_FILES, links.EDIT_OBJECT, links.EDIT_EFFECT}
