"""A heavy job waits for free memory up to a limit, a job that runs too long leaves a stack report."""

from __future__ import annotations

import threading

import pytest

from annotoolbox.suite import jobguard


def test_wait_for_memory_waits_until_the_floor_is_reached():
    readings = iter([100.0, 200.0, 5000.0])
    slept = []
    now = [0.0]

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    waited = jobguard.wait_for_memory(1000.0, 60.0, lambda: next(readings), sleep, lambda: now[0])
    assert slept == [1.0, 1.0]
    assert waited == 2.0


def test_wait_for_memory_gives_up_at_the_limit():
    now = [0.0]

    def sleep(seconds):
        now[0] += seconds

    waited = jobguard.wait_for_memory(1000.0, 5.0, lambda: 1.0, sleep, lambda: now[0])
    assert waited == 5.0


def test_wait_for_memory_does_not_wait_where_the_commit_is_unknown():
    slept = []
    assert jobguard.wait_for_memory(1000.0, 5.0, lambda: None, slept.append) < 1.0
    assert not slept


def test_hang_report_lists_every_thread(tmp_path):
    path = jobguard.write_hang_report("viewer: open", 3.0, tmp_path / "logs")
    assert path is not None and path.parent == tmp_path / "logs"
    text = path.read_text(encoding="utf-8")
    assert "viewer: open ran over 3 s" in text and "MainThread" in text


def test_hang_report_is_none_when_it_cannot_be_written(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    assert jobguard.write_hang_report("job", 1.0, blocker / "logs") is None


def test_watch_hang_fires_for_a_job_that_runs_over_and_not_for_one_that_ends():
    fired = threading.Event()
    calls = []

    def write(name, seconds, folder):
        calls.append(name)
        fired.set()

    with jobguard.watch_hang("slow", 0.05, write=write):
        assert fired.wait(5.0)
    fired.clear()
    with jobguard.watch_hang("quick", 30.0, write=write):
        pass
    assert not fired.wait(0.2)
    assert calls == ["slow"]


def test_guarded_runs_the_work_and_returns_its_result(monkeypatch, tmp_path):
    monkeypatch.setattr(jobguard, "wait_for_memory", lambda: 0.0)
    assert jobguard.guarded(lambda: 42, "job", tmp_path)() == 42


def test_guarded_lets_the_works_error_through(monkeypatch, tmp_path):
    monkeypatch.setattr(jobguard, "wait_for_memory", lambda: 0.0)

    def work():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        jobguard.guarded(work, "job", tmp_path)()
