"""``suite.shell.commands``: the command registry and the Toolbox's one key map (no key twice, no typing key outside a view)."""

from __future__ import annotations

import pytest

from annotoolbox.infra import i18n
from annotoolbox.suite.shell import commands


def test_the_standard_key_map_has_no_clash_and_no_typing_key_outside_the_view():
    registry = commands.standard_registry()
    assert registry.clashes() == []
    assert registry.typing_keys_outside_view() == []
    assert {c.id for c in registry if c.scope == commands.VIEW} >= {"view.frame", "view.move", "view.play"}


def test_the_map_has_the_keys_the_design_names():
    keys = commands.standard_registry().key_map()
    for key in ("Ctrl+1", "Ctrl+9", "Ctrl+Shift+P", "Ctrl+P", "Ctrl+,", "F1", "F11", "Ctrl+Q", "Alt+Left", "Ctrl+N",
                "Ctrl+Shift+S", "Ctrl+Shift+Z", "F5", "Shift+F5", "F7", "F8", "Shift+F8", "Ctrl+=", "Ctrl+-", "Ctrl+0"):  # fmt: skip
        assert key in keys, key


def test_every_label_of_the_map_is_a_string_of_the_interface():
    for command in commands.standard_registry():
        if command.label:
            assert i18n.tr(command.label) != command.label, command.label


@pytest.mark.parametrize(
    ("written", "normal"),
    [("ctrl+shift+s", "Ctrl+Shift+S"), ("Shift+Ctrl+S", "Ctrl+Shift+S"), ("ctrl+,", "Ctrl+,"), ("escape", "Esc"),
     ("f", "F"), ("Ctrl++", "Ctrl++"), ("", "")],
)  # fmt: skip
def test_a_key_is_written_one_way(written, normal):
    assert commands.normalize_key(written) == normal


def test_a_key_that_is_no_key_is_refused():
    with pytest.raises(ValueError, match="no modifier"):
        commands.normalize_key("Hyper+S")


def test_what_types_is_told_from_what_does_not():
    assert all(commands.is_typing_key(k) for k in ("F", "Shift+W", "Space", "5"))
    assert not any(commands.is_typing_key(k) for k in ("Ctrl+F", "F5", "Home", "Del", "Alt+Left", "Ctrl+,"))


def test_a_clash_is_found_in_one_app_and_with_a_global_key_but_not_between_apps_or_view_and_text():
    registry = commands.standard_registry()
    registry.add(commands.SCommand("a.one", literal="One", keys=("Ctrl+K",), app="a"))
    registry.add(commands.SCommand("b.one", literal="One", keys=("Ctrl+K",), app="b"))
    assert registry.clashes() == []  # two apps are never in front together
    registry.add(commands.SCommand("a.two", literal="Two", keys=("Ctrl+K",), app="a"))
    registry.add(commands.SCommand("a.quit", literal="Quit", keys=("ctrl+q",), app="a"))
    assert registry.clashes() == [("Ctrl+K", ("a.one", "a.two")), ("Ctrl+Q", ("a.quit", "shell.quit"))]
    other = commands.CRegistry()
    other.add(commands.SCommand("v.x", literal="V", keys=("X",), scope=commands.VIEW, app="a"))
    other.add(commands.SCommand("t.x", literal="T", keys=("X",), scope=commands.TEXT, app="a"))
    assert other.clashes() == []


def test_a_typing_key_on_an_app_command_is_reported():
    registry = commands.CRegistry([commands.SCommand("a.go", literal="Go", keys=("G",), app="a")])
    assert registry.typing_keys_outside_view() == [("a.go", "G")]


def test_an_id_twice_or_a_bad_id_or_scope_is_refused():
    registry = commands.CRegistry([commands.SCommand("a.b")])
    with pytest.raises(ValueError, match="twice"):
        registry.add(commands.SCommand("a.b"))
    with pytest.raises(ValueError, match="lower case"):
        commands.SCommand("A B")
    with pytest.raises(ValueError, match="scope"):
        commands.SCommand("a.c", scope="nowhere")


def test_menu_and_palette_are_read_from_the_registry():
    registry = commands.standard_registry()
    registry.add(commands.SCommand("a.mine", literal="Alpha", app="a", menu=("file",), order=15))
    registry.add(commands.SCommand("b.mine", literal="Beta", app="b"))
    assert [c.id for c in registry.in_menu(("file",))][:3] == ["doc.new", "a.mine", "doc.open"]
    assert "a.mine" in [c.id for c in registry.for_palette("a")]
    assert "b.mine" not in [c.id for c in registry.for_palette("a")]
    assert "app.switch1" not in [c.id for c in registry.for_palette("")]  # the switcher keys are no palette entries
    registry.remove_app("a")
    assert "a.mine" not in registry and "shell.quit" in registry


def test_a_persons_own_keys_replace_the_defaults_and_what_is_wrong_is_said():
    registry = commands.standard_registry()
    said = registry.apply_user_keys(
        {"doc.save": ["ctrl+alt+s"], "no.such": ["F9"], "doc.open": "Ctrl+O", "doc.new": ["Hyper+N"]}
    )
    assert registry.get("doc.save").keys == ("Ctrl+Alt+S",)
    assert registry.get("doc.open").keys == ("Ctrl+O",)  # not a list: kept as it was
    assert len(said) == 3 and any("no such command" in line for line in said)
    assert registry.apply_user_keys("garbage") == []
