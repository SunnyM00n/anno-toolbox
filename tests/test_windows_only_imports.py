"""Every module of the package imports where ``ctypes`` and Qt have no Windows-only names (Linux, macOS): a Windows
library is loaded, its function types are made and Qt's Direct3D classes are imported where they are used, never at
import. Run in a child process with those names hidden, so the check runs on Windows too."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests import packagesource

import annotoolbox as package

WINDOWS_ONLY = ("WINFUNCTYPE", "WinDLL", "windll", "OleDLL", "oledll", "HRESULT", "WinError", "FormatError",
                "GetLastError", "get_last_error", "set_last_error")  # fmt: skip
QT_WINDOWS_ONLY = ("QRhiD3D11InitParams", "QRhiD3D12InitParams")  # Qt's Direct3D backends: its Windows builds

SCRIPT = """
import ctypes, importlib, json, pkgutil, sys
for name in {names!r}:
    if hasattr(ctypes, name):
        delattr(ctypes, name)
try:
    from PySide6 import QtGui
except ImportError:
    QtGui = None
for name in {qt_names!r}:
    if QtGui is not None and hasattr(QtGui, name):
        delattr(QtGui, name)
import {pkg} as package
failed = {{}}
for info in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
    if info.name.endswith(".__main__"):  # runs the command line
        continue
    try:
        importlib.import_module(info.name)
    except ModuleNotFoundError as exc:
        if (exc.name or "").startswith(package.__name__):
            failed[info.name] = f"ModuleNotFoundError: {{exc}}"
        # else an optional package (PySide6, numpy ...) is not installed: not this check's concern
    except BaseException as exc:
        failed[info.name] = f"{{type(exc).__name__}}: {{exc}}"
print(json.dumps(failed))
"""


def _import_time_uses(tree: ast.Module) -> list[int]:
    """The lines where a Windows-only name is used outside any function body: what runs when the module imports (a
    function's decorators and defaults run then too, its body does not)."""
    found: list[int] = []
    is_deferred = any(  # `from __future__ import annotations`: an annotation is never evaluated
        isinstance(node, ast.ImportFrom) and node.module == "__future__" and node.names[0].name == "annotations"
        for node in tree.body
    )

    def visit(node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            parts = [*getattr(node, "decorator_list", []), *node.args.defaults, *node.args.kw_defaults]
            for part in parts:
                if part is not None:
                    visit(part)
            return
        if isinstance(node, ast.AnnAssign) and is_deferred:
            for part in (node.target, node.value):
                if part is not None:
                    visit(part)
            return
        is_ctypes = isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "ctypes"
        if is_ctypes and node.attr in WINDOWS_ONLY or isinstance(node, ast.Attribute) and node.attr in QT_WINDOWS_ONLY:
            found.append(node.lineno)
        if isinstance(node, ast.ImportFrom) and node.module in ("ctypes", "PySide6.QtGui"):
            if any(alias.name in (*WINDOWS_ONLY, *QT_WINDOWS_ONLY) for alias in node.names):
                found.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(tree)
    return found


@pytest.mark.xdist_group("package_scan")
def test_no_module_uses_a_windows_only_name_where_it_imports():
    found = {
        path.relative_to(packagesource.PACKAGE).as_posix(): lines
        for path in packagesource.files()
        if (lines := _import_time_uses(packagesource.tree(path)))
    }
    assert found == {}, "load the library or make the type inside the function that uses it"


def test_the_scan_sees_a_windows_name_at_import_and_not_inside_a_function():
    code = (
        "import ctypes\nfrom ctypes import windll\nLIB = ctypes.WinDLL('x')\n\n"
        "def inside():\n    return ctypes.WinDLL('x'), ctypes.windll\n\n"
        "def default(a=ctypes.WINFUNCTYPE(None)):\n    pass\n"
        "class C:\n    lib = ctypes.windll.user32\n    def method(self):\n        return ctypes.HRESULT\n"
    )
    assert _import_time_uses(ast.parse(code)) == [2, 3, 8, 11]
    kept = "from __future__ import annotations\nimport ctypes\nloaded: dict[str, ctypes.WinDLL] = {}\n"
    assert _import_time_uses(ast.parse(kept)) == []  # an annotation is a string there
    assert _import_time_uses(ast.parse(kept.replace("from __future__ import annotations\n", ""))) == [2]


@pytest.mark.slow
def test_every_module_imports_without_the_windows_only_ctypes_names():
    src = Path(package.__file__).resolve().parents[1]
    env = {**os.environ, "PYTHONPATH": str(src), "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen"}
    code = SCRIPT.format(names=WINDOWS_ONLY, qt_names=QT_WINDOWS_ONLY, pkg=package.__name__)
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=src, timeout=600, check=False
    )
    lines = [ln for ln in done.stdout.splitlines() if ln.startswith("{")]
    assert done.returncode == 0 and lines, done.stdout[-3000:] + done.stderr[-3000:]
    assert json.loads(lines[-1]) == {}
