"""Every tool bar has a fixed object name: QMainWindow.saveState keys a bar by it and warns on the command line
about a bar without one (seen 2026-12-10 for the island editor's two bars)."""

import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "src" / "annotoolbox"
MADE = re.compile(r"^(\s*)(?:self\.)?(\w+(?:\.\w+)?) = QToolBar\(([^\n]*)", re.MULTILINE)


def test_every_tool_bar_is_named():
    unnamed = []
    for path in SOURCE.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for match in MADE.finditer(text):
            name = match.group(2)
            following = text[match.end() : match.end() + 600]
            if "objectName=" not in match.group(3) and f"{name}.setObjectName(" not in following:
                line = text.count("\n", 0, match.start()) + 1
                unnamed.append(f"{path.relative_to(SOURCE)}:{line} {name}")
    assert not unnamed, "QToolBar without setObjectName: " + ", ".join(unnamed)
