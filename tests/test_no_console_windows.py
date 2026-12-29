"""Every program the package or a script starts opens no console window when its parent has none (the installed
program is windowed, an agent's shell has no console): a console tool would flash a window of its own and take the
focus (Qt's shader baker did, once per shader). The package passes ``processes.NO_WINDOW`` to a call that captures its
output, the scripts ``nowindow.NO_WINDOW`` to every call, and a worker pool takes ``processes.spawn_context()``; the
tests' own starts get the flag from ``tests/nowindow.py`` (CONTRIBUTING "Tests and windows")."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests import nowindow, packagesource

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "annotoolbox"
CALLS = {"run", "Popen", "check_output", "call", "check_call"}
QUIET = {"capture_output", "stdout", "stderr"}


def _unhidden(tree: ast.AST, is_every_call: bool = False) -> list[int]:
    lines = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in CALLS):
            continue
        if not (isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess"):
            continue
        names = {k.arg for k in node.keywords if k.arg}
        spread = [ast.unparse(k.value) for k in node.keywords if k.arg is None]
        hidden = "creationflags" in names or "startupinfo" in names or any("NO_WINDOW" in s for s in spread)
        # in the package a call that prints into its caller's terminal keeps that console
        if (is_every_call or names & QUIET) and not hidden:
            lines.append(node.lineno)
    return lines


def _unspawned(tree: ast.AST) -> list[int]:
    """Lines that start worker processes through ``multiprocessing`` without ``processes.spawn_context()``."""
    lines = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = ast.unparse(node.func)
        if name.endswith("get_context") and "spawn_context" not in name:
            lines.append(node.lineno)
        if name.endswith("ProcessPoolExecutor"):
            if not any(k.arg == "mp_context" for k in node.keywords):  # a context comes from get_context, checked above
                lines.append(node.lineno)
    return lines


@pytest.mark.xdist_group("package_scan")
def test_every_captured_tool_call_starts_without_a_console_window():
    found = {}
    for path in packagesource.files(PACKAGE):
        if lines := _unhidden(packagesource.tree(path)):
            found[path.relative_to(PACKAGE).as_posix()] = lines
    assert found == {}, "pass **processes.NO_WINDOW (infra/processes.py) to these calls"


@pytest.mark.xdist_group("package_scan")
def test_every_worker_pool_of_the_package_starts_without_a_console_window():
    found = {}
    for path in packagesource.files(PACKAGE):
        if path.name != "processes.py" and (lines := _unspawned(packagesource.tree(path))):
            found[path.relative_to(PACKAGE).as_posix()] = lines
    assert found == {}, "start the pool with mp_context=processes.spawn_context() (infra/processes.py)"


def test_every_script_call_starts_without_a_console_window():
    found = {}
    for path in sorted((ROOT / "scripts").glob("*.py")):
        if lines := _unhidden(ast.parse(path.read_text(encoding="utf-8")), is_every_call=True):
            found[path.name] = lines
    assert found == {}, "pass **NO_WINDOW (from nowindow import NO_WINDOW, scripts/nowindow.py) to these calls"


def test_the_check_sees_a_call_without_the_flag():
    code = "import subprocess\nsubprocess.run(['qsb'], capture_output=True)\nsubprocess.run(['a'], **NO_WINDOW, text=True, capture_output=True)\n"
    assert _unhidden(ast.parse(code)) == [2]
    assert _unhidden(ast.parse("import subprocess\nsubprocess.run(['a'])\n"), is_every_call=True) == [2]


def test_the_check_sees_a_pool_without_the_spawn_context():
    code = "ProcessPoolExecutor(2)\nProcessPoolExecutor(2, mp_context=ctx)\nmultiprocessing.get_context('spawn')\n"
    assert _unspawned(ast.parse(code)) == [1, 3]


@pytest.mark.skipif(os.name != "nt", reason="console windows are a Windows matter")
def test_a_test_start_gets_no_console_window():
    nowindow.install()
    done = subprocess.run([sys.executable, "-c", "pass"], check=True)
    assert done.returncode == 0
    flags = []
    original = subprocess._winapi.CreateProcess  # type: ignore[attr-defined]  # Windows only
    subprocess._winapi.CreateProcess = lambda *a: (flags.append(a[5]), original(*a))[1]  # type: ignore[attr-defined]
    try:
        subprocess.run([sys.executable, "-c", "pass"], check=True)
        subprocess.run([sys.executable, "-c", "pass"], check=True, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    finally:
        subprocess._winapi.CreateProcess = original  # type: ignore[attr-defined]
    assert flags[0] & subprocess.CREATE_NO_WINDOW
    assert not flags[1] & subprocess.CREATE_NO_WINDOW  # a start that sets its own flags is left alone


@pytest.mark.skipif(os.name != "nt", reason="console windows are a Windows matter")
def test_a_worker_start_carries_the_flag():
    from annotoolbox.infra import processes

    seen = []

    class Real:
        @staticmethod
        def CreateProcess(*args):  # the call it stands in for
            seen.append(args)
            return "started"

        other = 5

    hidden = processes._HiddenWinapi(Real)
    assert hidden.CreateProcess("python", "cmd", None, None, False, 0, None, None, None) == "started"
    assert seen[0][5] == subprocess.CREATE_NO_WINDOW
    assert seen[0][:5] == ("python", "cmd", None, None, False) and seen[0][6:] == (None, None, None)
    assert hidden.other == 5


@pytest.mark.skipif(os.name != "nt", reason="console windows are a Windows matter")
def test_the_spawn_context_hides_the_workers_of_a_pool():
    from multiprocessing import popen_spawn_win32

    from annotoolbox.infra import processes

    assert processes.spawn_context().get_start_method() == "spawn"
    if os.name == "nt":
        assert isinstance(popen_spawn_win32._winapi, processes._HiddenWinapi)  # type: ignore[attr-defined]


@pytest.mark.skipif(os.name != "nt", reason="console windows are a Windows matter")
def test_a_hidden_start_still_prints_where_the_test_does(capfd):
    nowindow.install()
    subprocess.run([sys.executable, "-c", "print('from the child')"], check=True)
    assert "from the child" in capfd.readouterr().out


def test_a_script_start_that_prints_hands_on_its_output_handles(monkeypatch):
    scripts = str(ROOT / "scripts")
    monkeypatch.syspath_prepend(scripts)
    import nowindow as script_flag

    monkeypatch.setattr(script_flag, "NO_WINDOW", {"creationflags": 1})
    echo = script_flag._echo()
    assert echo["creationflags"] == 1 and isinstance(echo["stdout"], int) and isinstance(echo["stderr"], int)
    monkeypatch.setattr(script_flag, "NO_WINDOW", {})
    assert script_flag._echo() == {}
