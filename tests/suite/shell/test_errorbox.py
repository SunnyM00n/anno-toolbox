"""suite.shell.errorbox: the box for an error nobody caught, only where a Qt application can show it."""

from __future__ import annotations

import sys
import threading

from annotoolbox.suite import cli
from annotoolbox.suite.shell import errorbox


def test_without_qt_loaded_or_off_the_main_thread_nothing_is_shown(monkeypatch):
    monkeypatch.delitem(sys.modules, "PySide6", raising=False)
    errorbox.show("boom", None)  # no Qt in the process: nothing to show, nothing raised
    monkeypatch.setitem(sys.modules, "PySide6", object())
    seen = []
    worker = threading.Thread(target=lambda: seen.append(errorbox.show("boom", None)))
    worker.start()
    worker.join()
    assert seen == [None]  # a thread's error is only logged


def test_the_command_line_module_has_no_qt_of_its_own():
    import ast
    from pathlib import Path

    tree = ast.parse(Path(cli.__file__).read_text(encoding="utf-8"))
    names = {
        alias.name if isinstance(node, ast.Import) else node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in (node.names if isinstance(node, ast.Import) else [None])
    }
    assert not [name for name in names if name.startswith("PySide6")]
