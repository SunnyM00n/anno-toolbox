"""Every app's own shortcuts against the Toolbox's key map: a key of ``commands.standard`` means that command in every
app, so an entry that carries it for something else is a clash (docs/ux-design.md C.3). English."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import QAbstractButton, QMainWindow

from annotoolbox.infra import i18n
from annotoolbox.suite.apps import apps
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import commands, shell

APPS = (
    "islands", "assets", "ui", "viewer", "objects", "sound", "mods", "texts", "maps", "saves", "particles",
    "converter",
)  # fmt: skip

# Entries that carry a key of the map in other words than the command's name, each one the command of that key:
SAME_AS: dict[str, tuple[str, ...]] = {
    "Ctrl+O": ("add",),  # Converter: "Add files..." opens the files
    "Ctrl+D": ("copy",),  # Assets: "Copy this asset" makes a copy under a new id
    "Ctrl+F": ("shortcut",),  # ``widgets.find_key``: a bare shortcut to the search box
    "Ctrl+Shift+B": ("build",),  # Islands: "Build & install" is the map's Build
    "F1": ("shortcut",),  # Islands: a bare shortcut to its keyboard page, the map's Help
    "Del": ("remove",),
    "F": ("fit", "frame"),
    "Home": ("fit",),
    "W": ("move",),
    "E": ("rotate",),  # the handle tool and Maps' quarter turn
    "R": ("scale",),
    "Space": ("play",),
    "F7": ("check",),
    "F8": ("untranslated",),  # Texts and Translate: the next problem is the next empty cell
    "Ctrl+Tab": ("next",),
    "Ctrl+Shift+Tab": ("previous",),
    "F5": ("refresh", "rescan", "compare", "convert", "play"),  # run or look again, in each app's word
    "Shift+F5": ("design",),  # the UI editor's Design mode stops Play mode
}


def own_keys(root) -> list[tuple[str, str]]:
    """(text, key) of every shortcut under ``root``: menu entries, tool bar actions, bare shortcuts and buttons."""
    found: list[tuple[str, str]] = []
    for action in root.findChildren(QAction):
        found += [(action.text(), seq.toString()) for seq in action.shortcuts()]
    found += [("shortcut", shortcut.key().toString()) for shortcut in root.findChildren(QShortcut)]
    found += [(b.text(), b.shortcut().toString()) for b in root.findChildren(QAbstractButton) if b.shortcut()]
    return [(text.replace("&", ""), commands.normalize_key(key)) for text, key in found if key]


def taken(root) -> list[tuple[str, str]]:
    """The entries under ``root`` that carry a key of the map but share no word with the command it names."""
    registry = commands.standard_registry()
    out = set()
    for text, key in own_keys(root):
        names = [registry.get(cid).text().lower().rstrip("….") for cid in registry.key_map().get(key, [])]
        shown = text.lower()
        if (
            names
            and not any(shown.startswith(name) for name in names)
            and not any(s in shown for s in SAME_AS.get(key, ()))
        ):
            out.add((text, key))
    return sorted(out)


@pytest.fixture
def suite(qt, tmp_path):
    i18n.use("en")
    settings = CSettings(workspace=str(tmp_path / "ws"), mods=str(tmp_path / "mods"))
    path = tmp_path / "settings.json"
    settings.save(path)
    window = shell.CSuiteWindow(list(apps.BUILTIN), settings, path)
    yield window
    window.close()


def test_no_app_gives_a_key_of_the_map_another_meaning(qt, suite):
    found = {}
    for app in APPS:
        page = suite.show_app(app)
        qt.processEvents()
        found[app] = taken(page)
    assert not any(found.values()), found


def test_translate_gives_no_key_of_the_map_another_meaning(qt):
    from annotoolbox.langedit.langwindow import LangWindow

    window = LangWindow()
    assert taken(window) == []
    window.close()


def test_the_scan_finds_the_clashes_the_apps_had(qt):
    old = QMainWindow()
    for text, key in (("Check the mods", "F6"), ("Reload", "Shift+F3"), ("Build mod", "Ctrl+B"), ("Save picture", "Ctrl+Shift+S"),
                      ("Cut assets", "Ctrl+Shift+X"), ("Next untranslated", "F3"), ("Show in Toolbox", "F5"),
                      ("Play", "Ctrl+0"), ("Save all", "Ctrl+Shift+S")):  # fmt: skip
        old.addAction(QAction(text, old, shortcut=QKeySequence(key)))
    assert [text for text, _key in taken(old)] == [
        "Check the mods", "Next untranslated", "Play", "Reload", "Save picture", "Show in Toolbox",
    ]  # fmt: skip


def test_the_rail_has_ctrl_1_to_9_and_no_other_key_of_the_map(qt, suite):
    keys = [action.shortcut().toString() for action in suite.m_switch_actions.values()]
    assert keys == [f"Ctrl+{n}" for n in range(1, 10)] + [""] * (len(keys) - 9)
    assert {"Ctrl+0", "Ctrl+Shift+1"}.isdisjoint(keys)
    assert set(keys) - {""} == {c.keys[0] for c in commands.standard() if c.id.startswith("app.switch")}


def test_the_keys_of_the_audits_clashes_are_the_map_ones(qt, suite):
    moved = {
        "mods": {"Check the active mods…": "F7", "Reload in the running game": "Ctrl+R", "Refresh": "F5"},
        "assets": {
            "Build mod (ModOps)…": "Ctrl+Shift+B",
            "Cut selected assets": "Ctrl+X",
            "Paste assets after the selected one": "Ctrl+V",
        },
        "maps": {"Rotate a quarter turn": "E"},
        "viewer": {"Save the picture…": "Ctrl+Shift+E"},
    }
    for app, wanted in moved.items():
        keys = dict(own_keys(suite.show_app(app)))
        assert {text: keys.get(text) for text in wanted} == wanted, keys
