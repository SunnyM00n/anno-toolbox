"""``infra.processes``: the process list, the kill command, the hidden console window and the free memory."""

from __future__ import annotations

import os
import subprocess

import pytest

from annotoolbox.infra import processes


def test_a_running_program_is_found_by_its_name_or_its_path_in_any_case(monkeypatch):
    monkeypatch.setattr(processes, "process_names", lambda: {"anno117.exe", "explorer.exe"})
    assert processes.running("Anno117.exe") and processes.running("Bin/Win64/ANNO117.EXE")
    assert not processes.running("Anno1800.exe")


@pytest.mark.real_process_list
def test_the_process_list_is_read_without_a_window_and_is_empty_when_the_system_cannot_say(monkeypatch):
    calls = []

    windows = os.name == "nt"
    listing = (
        '"System","4","Services","0","10 K"\n"Anno117.exe","99","Console","1","1 K"\n'
        if windows
        else "System\n/opt/Anno117.exe\n"
    )

    def fake(cmd, **kw):
        calls.append((cmd[0], kw))
        return type("Done", (), {"stdout": listing})

    monkeypatch.setattr(subprocess, "run", fake)
    assert processes.process_names() == {"system", "anno117.exe"}
    assert calls[0][0] == ("tasklist" if windows else "ps")
    if windows:  # no console window flashes up when a windowed app asks
        assert calls[0][1]["creationflags"] == subprocess.CREATE_NO_WINDOW

    def broken(cmd, **kw):
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(subprocess, "run", broken)
    assert processes.process_names() == set()


def test_a_kill_command_that_hangs_or_is_missing_is_given_up(monkeypatch):
    limits = []

    def hanging(command, timeout=None, **_options):
        limits.append(timeout)
        raise subprocess.TimeoutExpired(command, timeout or 0)

    monkeypatch.setattr(subprocess, "run", hanging)
    assert not processes.run_kill(["taskkill", "/PID", "1"]) and limits == [processes.KILL_TIMEOUT_S]
    monkeypatch.setattr(subprocess, "run", lambda command, **_options: (_ for _ in ()).throw(OSError(2, "gone")))
    assert not processes.run_kill(["pkill", "-P", "1"])
    done = type("Done", (), {"returncode": 0})
    monkeypatch.setattr(subprocess, "run", lambda command, **_options: done)
    assert processes.run_kill(["taskkill", "/PID", "1"])


def test_the_free_memory_is_a_positive_number_of_gb_or_unknown():
    free = processes.free_memory_gb()
    assert free is None or free > 0


def test_the_scripts_copy_of_the_no_window_rule_says_the_same():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "scripts" / "nowindow.py"
    spec = importlib.util.spec_from_file_location("scripts_nowindow", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # the script's copy adds a condition (it hides the window only without a console) but gives the same flag
    assert module.NO_WINDOW in ({}, processes.NO_WINDOW)
    assert processes.NO_WINDOW == ({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {})
