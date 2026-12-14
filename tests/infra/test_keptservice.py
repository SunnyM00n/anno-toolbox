"""The service over the store (``infra/keptservice``): one build per entry in a process, events, builds ahead and the
earlier build shown for the kinds that allow it."""

from __future__ import annotations

import threading
from dataclasses import replace
from pathlib import Path

import pytest

from annotoolbox.infra import keptplace, keptservice, keptstore

KIND = keptstore.SKind("t-service", 1, "install", False, "indexes")
STALE_KIND = keptstore.SKind("t-service-stale", 1, "install", True, "indexes")
QUICK = keptstore.SWait(timeout_s=5.0, stale_s=5.0, poll_s=0.01)
VALUE = {"names": ["a", "b"]}


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    keptservice.reset()
    yield tmp_path / "cache"
    keptservice.reset()


def test_threads_asking_for_one_entry_build_it_once_and_every_one_is_told(tmp_path: Path):
    path, key = tmp_path / "e.kept", keptstore.SKey("s", "anno117", "i", "b")
    built, told = [], []
    keptservice.subscribe(keptservice.CACHE_UPDATED, lambda **data: told.append(data["kind"]))
    gate, results = threading.Event(), []

    def build():
        built.append(1)
        assert gate.wait(5)
        return VALUE

    def ask():
        results.append(keptservice.fetch(path, KIND, key, build, wait=QUICK))

    threads = [threading.Thread(target=ask) for _ in range(4)]
    for thread in threads:
        thread.start()
    gate.set()
    for thread in threads:
        thread.join(10)
    assert built == [1] and results == [VALUE] * 4
    assert told == ["t-service"]  # told once, for the build, not for the reads


def test_a_listener_that_raises_does_not_stop_the_build_or_the_others(tmp_path: Path):
    seen = []

    def broken(**_data):
        raise RuntimeError("a listener's fault")

    keptservice.subscribe(keptservice.CACHE_UPDATED, broken)
    stop = keptservice.subscribe(keptservice.CACHE_UPDATED, lambda **data: seen.append(data["path"]))
    path = tmp_path / "e.kept"
    assert keptservice.fetch(path, KIND, keptstore.SKey("s"), lambda: VALUE) == VALUE
    assert seen == [str(path)]
    stop()
    keptservice.fetch(tmp_path / "f.kept", KIND, keptstore.SKey("s"), lambda: VALUE)
    assert seen == [str(path)]  # an unsubscribed listener hears nothing more


def test_a_build_that_fails_leaves_no_flight_and_the_next_try_builds(tmp_path: Path):
    path, key = tmp_path / "e.kept", keptstore.SKey("s")

    def fails():
        raise ValueError("no")

    with pytest.raises(ValueError, match="no"):
        keptservice.fetch(path, KIND, key, fails, wait=QUICK)
    assert keptservice.fetch(path, KIND, key, lambda: VALUE, wait=QUICK) == VALUE


def test_a_result_made_while_the_game_was_updated_is_returned_but_not_kept(tmp_path: Path):
    path, key = tmp_path / "e.kept", keptstore.SKey("s")
    assert keptservice.fetch(path, KIND, key, lambda: VALUE, is_current=lambda: False) == VALUE
    assert not path.exists()
    assert keptservice.fetch(path, KIND, key, lambda: VALUE, is_current=lambda: True) == VALUE
    assert path.exists()


def test_the_earlier_build_is_served_for_a_kind_that_allows_it_and_never_for_another(tmp_path: Path):
    old = keptplace.place_of("anno117", tmp_path / "game", "b1")
    new = keptplace.place_of("anno117", tmp_path / "game", "b2")
    for kind in (KIND, STALE_KIND):
        keptstore.write(old.entry(kind), kind, old.key("s1", (("language", "en"),)), VALUE)
    key = new.key("s2", (("language", "en"),))
    assert keptservice.previous(STALE_KIND, new, key) == (VALUE, "b1")
    assert keptservice.previous(KIND, new, key) is None  # an archive list or an asset index is never stale
    assert keptservice.previous(STALE_KIND, old, old.key("s1", (("language", "en"),))) is None  # no build before b1
    assert keptservice.previous(STALE_KIND, new, new.key("s2", (("language", "ger"),))) is None  # another setting
    assert keptservice.previous(replace(STALE_KIND, format=2), new, key) is None  # another format number


def test_a_damaged_earlier_entry_is_not_served_and_is_left_alone(tmp_path: Path):
    old = keptplace.place_of("anno117", tmp_path / "game", "b1")
    new = keptplace.place_of("anno117", tmp_path / "game", "b2")
    keptstore.write(old.entry(STALE_KIND), STALE_KIND, old.key("s1"), VALUE)
    old.entry(STALE_KIND).write_bytes(old.entry(STALE_KIND).read_bytes()[:-4])
    assert keptservice.previous(STALE_KIND, new, new.key("s2")) is None
    assert old.entry(STALE_KIND).exists()  # only the build that owns an entry deletes it


# Builds ahead


def test_a_build_ahead_runs_the_jobs_of_the_game_in_order_and_says_how_far_it_is(tmp_path: Path):
    ran, said = [], []
    keptservice.subscribe(
        keptservice.CACHE_PROGRESS, lambda **data: said.append((data["name"], data["done"], data["total"]))
    )
    keptservice.register_ahead(
        keptservice.SAheadJob("first", ("anno117",), lambda game, folder: ran.append(("first", game)))
    )
    keptservice.register_ahead(
        keptservice.SAheadJob("other", ("anno1800",), lambda game, folder: ran.append(("other", game)))
    )
    keptservice.register_ahead(
        keptservice.SAheadJob("second", ("anno117",), lambda game, folder: ran.append(("second", game)))
    )
    run = keptservice.build_ahead("anno117", tmp_path)
    assert run is not None and run.wait(10)
    assert ran == [("first", "anno117"), ("second", "anno117")]
    assert said[0] == ("first", 0, 2) and said[-1] == ("", 2, 2) and not run.m_failed
    assert not keptservice.is_building("anno117")


def test_a_failing_job_is_named_and_the_others_still_run(tmp_path: Path):
    ran = []

    def fails(game, folder):
        raise OSError("disk")

    keptservice.register_ahead(keptservice.SAheadJob("bad", ("anno117",), fails))
    keptservice.register_ahead(keptservice.SAheadJob("good", ("anno117",), lambda game, folder: ran.append(game)))
    run = keptservice.build_ahead("anno117", tmp_path)
    assert run is not None and run.wait(10)
    assert run.m_failed == ["bad"] and ran == ["anno117"]


def test_one_build_ahead_per_game_and_none_for_a_game_without_jobs(tmp_path: Path):
    gate = threading.Event()
    keptservice.register_ahead(keptservice.SAheadJob("slow", ("anno117",), lambda game, folder: gate.wait(5)))
    first = keptservice.build_ahead("anno117", tmp_path)
    assert first is not None and keptservice.is_building("anno117")
    assert keptservice.build_ahead("anno117", tmp_path) is None  # one under way already
    assert keptservice.build_ahead("anno2070", tmp_path) is None  # no job for the game
    gate.set()
    assert first.wait(10)


def test_a_cancelled_build_ahead_stops_after_the_job_under_way(tmp_path: Path):
    ran, gate, running = [], threading.Event(), threading.Event()

    def slow(game, folder):
        running.set()
        gate.wait(5)
        ran.append("slow")

    keptservice.register_ahead(keptservice.SAheadJob("a-slow", ("anno117",), slow))
    keptservice.register_ahead(keptservice.SAheadJob("b-never", ("anno117",), lambda game, folder: ran.append("never")))
    run = keptservice.build_ahead("anno117", tmp_path)
    assert run is not None and running.wait(10)  # the first job is under way when the run is cancelled
    run.cancel()
    gate.set()
    assert run.wait(10) and ran == ["slow"]
