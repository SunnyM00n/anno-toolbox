"""``centralmenu.adopt``: the entries of an app's menus enter the registry with the keys they have today."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QMainWindow

from annotoolbox.suite.shell import centralmenu, commands


def test_the_menus_of_an_app_become_commands_with_their_keys(qt):
    window = QMainWindow()
    file = window.menuBar().addMenu("&File")
    file.addAction("&Open…", QKeySequence("Ctrl+O"))
    file.addSeparator()
    file.addAction("Open…")
    sub = file.addMenu("More")
    sub.addAction("Deep")
    found = centralmenu.adopt(window, "demo")
    assert [(c.id, c.keys, c.text(), c.app) for c in found] == [
        ("demo.file.open", ("Ctrl+O",), "Open…", "demo"),
        ("demo.file.open-2", (), "Open…", "demo"),
    ]
    registry = commands.CRegistry(found)
    assert registry.clashes() == [] and len(registry) == 2


def test_an_adopted_key_that_the_map_uses_is_a_clash_the_registry_reports(qt):
    window = QMainWindow()
    window.menuBar().addMenu("Edit").addAction("Quit now", QKeySequence("Ctrl+Q"))
    registry = commands.standard_registry()
    for command in centralmenu.adopt(window, "demo"):
        registry.add(command)
    assert registry.clashes() == [("Ctrl+Q", ("demo.edit.quit-now", "shell.quit"))]


def test_the_central_keys_come_from_the_key_map(qt):
    assert centralmenu.key_of("shell.quit").toString() == "Ctrl+Q"
    assert centralmenu.key_of("shell.full_screen").toString() == "F11"
    assert centralmenu.key_of("shell.settings").toString() == centralmenu.SETTINGS_KEY
