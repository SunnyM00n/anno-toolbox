"""editor.modes, toolitems, sessionopen: the island editor's rules with no window."""

from __future__ import annotations

import ast
from pathlib import Path

from annotoolbox.editor import modes, toolitems
from annotoolbox.islandkit import sessionopen

EDITOR = Path(modes.__file__).parent


def test_the_rules_import_no_qt_and_no_window_module():
    for path in (EDITOR / "modes.py", EDITOR / "toolitems.py", EDITOR.parent / "islandkit" / "sessionopen.py"):
        name = path.stem
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imported = {
            (node.module or "") if isinstance(node, ast.ImportFrom) else alias.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for alias in (node.names if isinstance(node, ast.Import) else [None])
        }
        assert not [m for m in imported if m.startswith(("PySide6", "desktop"))], name
        assert not [m for m in imported if "desktop" in m], name


def test_an_island_offers_the_tools_of_its_kind_and_a_read_only_one_only_selects():
    assert "blocker" not in modes.modes_of({"kind": "anno117"}, {})["tools"]
    assert modes.modes_of({"kind": "anno1404", "editable": False}, {})["tools"] == {"select"}
    assert modes.game_tools(None) == set(modes.TOOLS)
    assert modes.game_tools(("anno117",)) == set(modes.TOOLS) - modes.NO_TOOLS["anno117"]


def test_a_tool_has_a_button_and_a_mode_and_the_items_are_whole_for_every_game():
    assert modes.tool_action("height", {"mode": "ramp", "plant": True}) == "tool_ramp"
    assert modes.palette_action("height") == "pick_height" and modes.tool_action("select", {}) is None
    assert modes.mode_of("water") == "path" and modes.mode_of("select", is_read_only=True) == "view"
    assert modes.mode_of(None) == "none" and set(modes.MODES) >= {modes.mode_of(t) for t in modes.TOOLS}
    every = {item.id for item in toolitems.ITEMS}
    whole = toolitems.items_for(None, set())
    left = every - {item.id for item in whole}
    assert left <= set(toolitems.ITEM_FEATURES)  # only an item whose module the edition lacks is ever left out
    assert whole is toolitems.ITEMS or left  # none left out: the same items, not a copy
    assert sessionopen.SLOT_GAMES == ("anno117", "anno1800")
