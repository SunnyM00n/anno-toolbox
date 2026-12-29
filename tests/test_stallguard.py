"""The watchdog that ends a parallel run whose workers went silent (tests/stallguard.py)."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from tests import hangguard, stallguard

ROOT = Path(__file__).resolve().parents[1]
needs_xdist = pytest.mark.skipif(importlib.util.find_spec("xdist") is None, reason="pytest-xdist is not installed")

CONFTEST = """
import sys
sys.path.insert(0, {root!r})
from tests import stallguard


def pytest_configure(config):
    stallguard.install(config)
"""

TESTS = """
import os, time
from pathlib import Path


def test_quick_{n}():
    time.sleep(0.05)


def test_the_channel_goes_quiet_{n}():
    Path(os.environ["STALL_PIDS"], str(os.getpid())).write_text("x")
    if os.environ.get("STALL_BLOCK"):
        time.sleep(300)
"""


def alive(pid: int) -> bool:
    if os.name == "nt":  # os.kill(pid, 0) would end the process there
        listed = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, stdin=subprocess.DEVNULL, text=True
        )
        return str(pid) in listed.stdout
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def scratch_run(tmp_path: Path, limit: float, block: bool) -> subprocess.CompletedProcess:
    """A pytest run with two workers over a scratch folder whose only plugin is the watchdog."""
    (tmp_path / "pids").mkdir()
    (tmp_path / "conftest.py").write_text(CONFTEST.format(root=str(ROOT)), encoding="utf-8", newline="\n")
    for n in range(4):
        (tmp_path / f"test_part{n}.py").write_text(TESTS.format(n=n), encoding="utf-8", newline="\n")
    env = {k: v for k, v in os.environ.items() if k != "PYTEST_ADDOPTS"}
    env.update(ANNO_TEST_STALL=str(limit), ANNO_TEST_STALL_DIR=str(tmp_path / "out"), STALL_PIDS=str(tmp_path / "pids"))
    env["STALL_BLOCK"] = "1" if block else ""
    command = [sys.executable, "-m", "pytest", "-q", "-n", "2", "-p", "no:cacheprovider", "--rootdir", str(tmp_path)]
    command += ["--confcutdir", str(tmp_path), str(tmp_path)]
    return subprocess.run(
        command,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        timeout=180,
        check=False,
    )


@needs_xdist
@pytest.mark.slow
def test_a_parallel_run_that_goes_silent_ends_with_the_diagnosis_and_no_worker_is_left(tmp_path):
    started = time.monotonic()
    done = scratch_run(tmp_path, limit=8.0, block=True)
    assert done.returncode == stallguard.EXIT_CODE, done.stdout + done.stderr
    assert time.monotonic() - started < 120  # not the 300 s the tests would have slept
    assert "pytest: no worker reported for" in done.stderr and "deadlock; diagnosis in " in done.stderr
    files = list((tmp_path / "out").glob("stall-*.txt"))
    assert len(files) == 1
    text = files[0].read_text(encoding="utf-8")
    assert "STALL: no worker event for" in text and "the controller's stacks" in text
    assert "gw0:" in text and "gw1:" in text and "given and not reported" in text
    assert "test_the_channel_goes_quiet" in text  # the test that was started and never finished
    assert "py-spy of gw0, pid" in text and "py-spy of gw1, pid" in text
    if stallguard.py_spy():  # the worker's own stack: where its test sits
        assert text.count("test_the_channel_goes_quiet") >= 4
    pids = [int(p.name) for p in (tmp_path / "pids").iterdir()]
    assert pids
    deadline = time.monotonic() + 90  # a loaded machine ends a process late; the run itself is over
    while any(alive(pid) for pid in pids) and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not any(alive(pid) for pid in pids), "a worker outlived the run"


@needs_xdist
@pytest.mark.slow
def test_a_normal_parallel_run_is_left_alone(tmp_path):
    done = scratch_run(tmp_path, limit=60.0, block=False)
    assert done.returncode == 0, done.stdout + done.stderr
    assert not (tmp_path / "out").exists()


def stub_config(tmp_path: Path) -> SimpleNamespace:
    return SimpleNamespace(rootpath=tmp_path, pluginmanager=SimpleNamespace(getplugin=lambda _name: None))


def test_the_diagnosis_names_what_each_worker_did_last_and_what_was_in_flight(tmp_path):
    now = [100.0]
    plugin = stallguard.StallPlugin(stub_config(tmp_path), 10.0, tmp_path / "out", clock=lambda: now[0])
    plugin.collected = 7
    plugin.last_event["gw3"] = (40.0, "call passed tests/test_x.py::test_y")
    plugin.nodes["gw3"] = SimpleNamespace(gateway=SimpleNamespace(id="gw3"))
    plugin.started["tests/test_x.py::test_z"] = 70.0
    text = plugin.diagnosis(60.0, stacks=False)
    assert "no worker event for 60 s (limit 10 s" in text and "finished: 0 of 7" in text
    assert "gw3: 60 s ago, call passed tests/test_x.py::test_y" in text
    assert "30 s: tests/test_x.py::test_z" in text


def test_the_end_writes_the_file_prints_the_line_and_exits_with_the_code(tmp_path, capsys):
    exits: list[int] = []
    plugin = stallguard.StallPlugin(stub_config(tmp_path), 10.0, tmp_path / "out", exit_run=exits.append)
    plugin.end(42.0)
    assert exits == [stallguard.EXIT_CODE] and plugin.fired.is_set()
    assert len(list((tmp_path / "out").glob("stall-*.txt"))) == 1
    assert "pytest: no worker reported for 42 s - deadlock; diagnosis in out" in capsys.readouterr().err


def test_a_silence_past_the_limit_fires_once_and_progress_holds_it_off(tmp_path):
    exits: list[int] = []
    plugin = stallguard.StallPlugin(stub_config(tmp_path), 0.4, tmp_path / "out", exit_run=exits.append)
    plugin.touch()
    for _ in range(8):  # events keep coming: no end
        time.sleep(0.1)
        plugin.touch()
    assert not exits
    assert plugin.fired.wait(30) and exits == [stallguard.EXIT_CODE]
    plugin.pytest_sessionfinish()


def test_a_run_that_finished_is_not_ended_afterwards(tmp_path):
    exits: list[int] = []
    plugin = stallguard.StallPlugin(stub_config(tmp_path), 0.4, tmp_path / "out", exit_run=exits.append)
    plugin.touch()
    plugin.pytest_sessionfinish()
    time.sleep(1.0)
    assert not exits and not plugin.fired.is_set()


@needs_xdist
def test_it_installs_only_on_the_controller_of_a_parallel_run(tmp_path):
    registered: list[object] = []
    manager = SimpleNamespace(register=lambda plugin, name: registered.append(name))

    def config(processes, **more):
        option = SimpleNamespace(numprocesses=processes)
        return SimpleNamespace(option=option, rootpath=tmp_path, pluginmanager=manager, **more)

    assert stallguard.install(config(0)) is None  # a serial run: the hang guard's per-test limit
    assert stallguard.install(config(2, workerinput={})) is None  # a worker only reports its process id
    assert registered == ["stallguard-pid"]
    assert stallguard.install(config(2)) is not None and registered == ["stallguard-pid", "stallguard"]


def test_an_xdist_that_hangs_after_a_worker_crash_is_too_old():
    assert stallguard.too_old("3.8.0") and stallguard.too_old("2.5.0")
    assert not stallguard.too_old("3.9.0") and not stallguard.too_old("4.0.1") and not stallguard.too_old("dev")


def test_the_limit_comes_from_the_environment_or_exceeds_the_longest_test(monkeypatch):
    monkeypatch.setenv("ANNO_TEST_STALL", "42")
    assert stallguard.seconds() == 42.0
    monkeypatch.delenv("ANNO_TEST_STALL")
    assert stallguard.seconds() > stallguard.LONGEST_TEST_S >= 900 and stallguard.seconds() > hangguard.seconds()


def test_without_py_spy_the_stacks_say_so(monkeypatch):
    monkeypatch.setattr(stallguard, "py_spy", lambda: None)
    assert "py-spy is not installed" in stallguard.stacks_of(1)


def test_a_py_spy_that_fails_to_start_is_reported_not_raised(monkeypatch, tmp_path):
    monkeypatch.setattr(stallguard, "py_spy", lambda: str(tmp_path / "no-such-py-spy"))
    assert "py-spy failed" in stallguard.stacks_of(1)


def test_the_worker_ending_survives_a_process_that_is_gone(tmp_path):
    plugin = stallguard.StallPlugin(stub_config(tmp_path), 10.0, tmp_path / "out")
    gone = subprocess.Popen([sys.executable, "-c", "pass"], stdin=subprocess.DEVNULL)
    gone.wait()
    popen = SimpleNamespace(pid=gone.pid)
    plugin.nodes["gw0"] = SimpleNamespace(gateway=SimpleNamespace(_io=SimpleNamespace(popen=popen)))
    plugin.end_workers()
