"""The mod's own modules never import ``devtools/``: it registers into them (world/gamesetup/devfeature, maps2070)."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "annotoolbox"
ENTRIES = {"cli/world.py", "cli/islandbuild.py"}  # the test-mod entries, which turn the developer features on


def _imports_devtools(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if "devtools" in (node.module or "").split(".") or any(alias.name == "devtools" for alias in node.names):
                return True
        elif isinstance(node, ast.Import) and any("devtools" in alias.name.split(".") for alias in node.names):
            return True
    return False


def test_no_module_outside_devtools_and_the_test_mod_entries_imports_devtools():
    found = []
    for path in SRC.rglob("*.py"):
        rel = path.relative_to(SRC).as_posix()
        if rel.startswith("devtools/") or rel in ENTRIES:
            continue
        text = path.read_text(encoding="utf-8")
        if "devtools" in text and _imports_devtools(ast.parse(text)):  # a file without the word imports nothing of it
            found.append(rel)
    assert found == []
