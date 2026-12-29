"""The guard that ends a hanging test with the stacks of every thread (tests/hangguard.py)."""

from __future__ import annotations

import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest
from tests import hangguard

ROOT = Path(__file__).resolve().parents[1]


def test_a_test_that_hangs_ends_the_process_with_the_stacks(tmp_path):
    script = tmp_path / "hang.py"
    script.write_text(
        textwrap.dedent(
            """
            import sys, threading
            sys.path.insert(0, ROOT)
            from tests import hangguard
            hangguard.arm("a stuck test", 0.5)
            threading.Event().wait(30)
            """
        ).replace("ROOT", repr(str(ROOT))),
        encoding="utf-8",
        newline="\n",
    )
    run = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert run.returncode == hangguard.EXIT_CODE
    assert "HANG: a stuck test ran over 0.5 s" in run.stderr and "hang.py" in run.stderr


def test_the_stacks_go_to_the_current_stderr_not_the_original_one(monkeypatch, tmp_path):
    # an xdist worker on Windows points the original stderr at NUL and keeps the real one as sys.stderr
    ended = threading.Event()
    monkeypatch.setattr(hangguard.os, "_exit", lambda code: ended.set())
    with open(tmp_path / "stderr.txt", "w", encoding="utf-8") as shown:
        monkeypatch.setattr(sys, "stderr", shown)
        disarm = hangguard.arm("a worker's test", 0.1)
        assert ended.wait(30)
        disarm()
    assert "HANG: a worker's test ran over 0.1 s" in (tmp_path / "stderr.txt").read_text(encoding="utf-8")


def test_a_disarmed_guard_leaves_the_process_alone():
    hangguard.arm("quick", 0.2)()


def test_the_limit_is_the_watched_tests_own():
    outside = hangguard.limit()
    disarm = hangguard.arm("slow", 900.0)
    assert hangguard.limit() == 900.0  # a child of this test may run that long
    disarm()
    assert hangguard.limit() == outside


@pytest.mark.time_limit(900)
def test_a_marked_test_is_watched_with_its_own_limit():
    assert hangguard.limit() == max(900.0, hangguard.seconds())


def test_the_limit_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("ANNO_TEST_TIMEOUT", "12.5")
    assert hangguard.seconds() == 12.5
    monkeypatch.setenv("ANNO_TEST_TIMEOUT", "soon")
    assert hangguard.seconds() == hangguard.DEFAULT_SECONDS


def test_one_watcher_thread_serves_every_test():
    first = hangguard.arm("one", 900.0)
    second = hangguard.arm("two", 900.0)
    watchers = [t for t in threading.enumerate() if t.name == "hang-guard"]
    first()
    second()
    assert len(watchers) == 1


def test_the_test_past_its_limit_is_named_not_one_still_in_time(monkeypatch, tmp_path):
    ended = threading.Event()
    monkeypatch.setattr(hangguard.os, "_exit", lambda code: ended.set())
    with open(tmp_path / "stderr.txt", "w", encoding="utf-8") as shown:
        monkeypatch.setattr(sys, "stderr", shown)
        calm = hangguard.arm("in time", 900.0)
        stuck = hangguard.arm("stuck", 0.1)
        assert ended.wait(30)
        stuck()
        calm()
    report = (tmp_path / "stderr.txt").read_text(encoding="utf-8")
    assert "HANG: stuck ran over 0.1 s" in report and "in time" not in report
