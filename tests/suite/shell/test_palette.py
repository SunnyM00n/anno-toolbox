"""``suite.shell.palette`` (rows, run, recent, console commands in the registry) and the shell's palette, offscreen."""

from __future__ import annotations

import pytest

from annotoolbox.suite.link.console import debugcommands as dc
from annotoolbox.suite.shell import commands, palette


def _registry(ran: list | None = None):
    ran = [] if ran is None else ran
    registry = commands.standard_registry()
    registry.bind("doc.save", lambda: ran.append("save"))
    registry.bind("doc.open", lambda: ran.append("open"))
    registry.bind("shell.quit", lambda: ran.append("quit"))
    registry.bind("doc.close", lambda: ran.append("close"), lambda: False)  # cannot run now
    registry.add(commands.SCommand("a.thing", literal="Zeta thing", app="a", run=lambda: ran.append("a")))
    registry.add(commands.SCommand("b.thing", literal="Beta thing", app="b", run=lambda: ran.append("b")))
    return registry, ran


def test_the_rows_hold_what_can_run_now_with_its_key_shown():
    registry, _ = _registry()
    texts = [row.text for row in palette.rows(registry, "a", "")]
    assert any(text.endswith("Ctrl+S") for text in texts) and "Zeta thing" in texts
    ids = [row.command_id for row in palette.rows(registry, "a", "")]
    assert "doc.close" not in ids  # disabled now
    assert "b.thing" not in ids  # another app's
    assert "shell.help" not in ids  # nothing to run


def test_every_word_typed_must_be_in_the_row_any_case():
    registry, _ = _registry()
    found = palette.rows(registry, "a", "SAVE  ctrl")
    assert [row.command_id for row in found] == ["doc.save"]
    assert palette.rows(registry, "a", "nothing like it") == []


def test_the_ones_used_last_stand_first_then_the_rest_by_name():
    registry, _ = _registry()
    plain = [row.command_id for row in palette.rows(registry, "a", "")]
    recent = ("a.thing", "shell.quit")
    ordered = [row.command_id for row in palette.rows(registry, "a", "", recent)]
    assert ordered[:2] == ["a.thing", "shell.quit"] and ordered[2:] == [i for i in plain if i not in recent]


def test_running_a_command_remembers_it_and_a_command_that_cannot_run_does_not():
    registry, ran = _registry()
    state: dict = {}
    assert palette.run(registry, "doc.save", state) and ran == ["save"]
    assert palette.run(registry, "doc.open", state) and palette.run(registry, "doc.save", state)
    assert state[palette.RECENT_KEY] == ["doc.save", "doc.open"]
    for refused in ("doc.close", "no.such", "shell.help"):
        assert not palette.run(registry, refused, state)
    assert ran == ["save", "open", "save"] and palette.recent_of({"recent": "text"}) == ()


def test_the_recent_list_is_short():
    state: dict = {}
    for number in range(palette.RECENT_LIMIT + 5):
        palette.remember(state, f"c.{number}")
    assert len(state[palette.RECENT_KEY]) == palette.RECENT_LIMIT and state[palette.RECENT_KEY][0] == "c.12"


def test_the_game_consoles_commands_enter_the_registry_named_after_the_console_and_run_the_console():
    opened: list[str] = []
    entered = palette.console_commands(dc.GAME, opened.append)
    assert len(entered) == len(dc.commands(dc.GAME))
    registry = commands.standard_registry()
    for command in entered:
        registry.add(command)  # every id is a valid, unique registry id
    first = entered[0]
    assert first.text().startswith("Game console: ") and first.id.startswith(palette.CONSOLE_PREFIX) and not first.keys
    registry.get(first.id).run()
    assert opened == [next(iter(dc.commands(dc.GAME)))]
    assert registry.clashes() == [] and registry.typing_keys_outside_view() == []


def test_the_console_has_a_menu_entry_and_the_print_key_is_in_the_map():
    registry = commands.standard_registry()
    assert registry.get(palette.CONSOLE_OPEN).menu == ("tools",) and registry.key_map()["Ctrl+Alt+P"] == ["doc.print"]


@pytest.fixture
def window(qt, tmp_path):
    from annotoolbox.suite import settings as st
    from annotoolbox.suite.shell import shell

    path = tmp_path / "settings.json"
    shown = shell.CSuiteWindow([], st.CSettings(workspace=str(tmp_path / "w"), mods=str(tmp_path / "m")), path)
    yield shown
    shown.close()


def test_the_shells_registry_binds_the_global_commands_and_lists_the_front_apps_menus(window):
    registry = window.command_registry()
    for command_id in ("shell.palette", "shell.settings", "shell.quit", "shell.full_screen", palette.CONSOLE_OPEN):
        assert registry.get(command_id).run is not None, command_id
    assert not any(
        c.id.startswith(palette.CONSOLE_PREFIX) and c.id != palette.CONSOLE_OPEN for c in registry
    )  # offline
    assert registry.clashes() == []


def test_a_users_own_key_lies_over_the_maps_and_a_bad_one_is_ignored(window):
    window.m_settings.apps[commands.SETTINGS_KEYS] = {"doc.save": ["ctrl+alt+s"], "no.such": ["F1"]}
    assert window.command_registry().get("doc.save").keys == ("Ctrl+Alt+S",)
    window.m_settings.apps[commands.SETTINGS_KEYS] = "garbage"
    assert window.command_registry().get("doc.save").keys == ("Ctrl+S",)


def test_the_status_bars_console_entry_is_there_only_while_a_game_is_linked(window, monkeypatch):
    from types import SimpleNamespace

    from annotoolbox.suite.link import livelink

    assert not window.m_console_button.isVisibleTo(window)  # offline
    monkeypatch.setattr(
        livelink,
        "current",
        lambda: SimpleNamespace(connected=True, status=lambda: SimpleNamespace(text="x", game="anno117")),
    )
    window.link_status.emit(SimpleNamespace(text="x"))
    assert window.m_console_button.isVisibleTo(window)
    assert any(
        c.id.startswith(palette.CONSOLE_PREFIX) and c.id != palette.CONSOLE_OPEN for c in window.command_registry()
    )


def test_the_palette_runs_the_command_picked(window, monkeypatch):
    from annotoolbox.suite.shell import palettewindow
    from annotoolbox.suite.widgets import widgets

    seen: list[str] = []
    monkeypatch.setattr(
        widgets,
        "pick_from_list",
        lambda parent, title, hint, rows, **options: (seen.extend(r for r, _ in rows("settings")), "shell.settings")[1],
    )
    called: list[bool] = []
    monkeypatch.setattr(window, "edit_settings", lambda *a: called.append(True) or True)
    assert window.open_command_palette() is True and called == [True]
    assert (
        any("Settings" in text for text in seen)
        and "shell.settings" in window.m_settings.apps["commandpalette"]["recent"]
    )
    monkeypatch.setattr(widgets, "pick_from_list", lambda *a, **k: None)  # cancelled
    assert palettewindow.ask(window, window.command_registry(), "", {}, None) is False


def test_the_console_window_is_titled_game_console_and_selects_a_command(window):
    palette_window = window.open_console("debug_ui")
    from annotoolbox.infra.i18n import tr

    assert palette_window.windowTitle() == tr("common.debug_commands") == "Game console"
    assert palette_window.m_list.currentItem().data(256) == "debug_ui"
    assert palette_window.show_command("no_such") is False
    palette_window.close()
