"""The store of what is kept between starts (``infra/keptstore``): a damaged or mismatched file is a miss and goes, a
pickle can name no code, one process builds an entry while the others wait, and the cleanup rule keeps two builds."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import subprocess
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest
from tests.infra import keptfakes

from annotoolbox.infra import buildcache, keptstore

KIND = keptstore.SKind("t-json", 3, "install", False, "indexes")
PICKLED = keptstore.SKind("t-pickle", 1, "install", False, "indexes", is_pickled=True)
KEY = keptstore.SKey("inputs-1", "anno117", "abc", "build-1", (("language", "eng"),), "1.0")
VALUE = {"index": {"data/a.txt": [0, 0]}, "deleted": ["x"]}
QUICK = keptstore.SWait(timeout_s=5.0, stale_s=5.0, poll_s=0.01)


@pytest.fixture(autouse=True)
def cache(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("ANNO2070_NO_CACHE", raising=False)
    return tmp_path / "cache"


@pytest.fixture
def entry(tmp_path: Path) -> Path:
    return tmp_path / "entry.kept"


def _claim_of(path: Path) -> str:
    return buildcache.digest(os.path.abspath(path))


@pytest.mark.parametrize("kind", [KIND, PICKLED], ids=["json", "pickle"])
def test_a_value_is_read_back_and_the_header_says_what_it_was_made_from(entry: Path, kind):
    keptstore.write(entry, kind, KEY, VALUE)
    assert keptstore.read(entry, kind, KEY) == VALUE
    header = json.loads(entry.read_bytes().split(b"\n", 1)[0])
    body = entry.read_bytes().split(b"\n", 1)[1]
    assert header["magic"] == keptstore.MAGIC and header["sha256"] == hashlib.sha256(body).hexdigest()
    assert (header["kind"], header["format"], header["game"]) == (kind.name, kind.format, "anno117")
    assert (header["install"], header["build"], header["inputs"], header["pack"]) == (
        "abc",
        "build-1",
        "inputs-1",
        "1.0",
    )
    assert header["settings"] == {"language": "eng"}


def test_a_large_json_body_is_gzipped(entry: Path):
    value = ["data/graphics/a-long-path.dds"] * 20_000
    keptstore.write(entry, KIND, KEY, value)
    assert entry.stat().st_size < keptstore.GZIP_FROM_BYTES
    assert keptstore.read(entry, KIND, KEY) == value


@pytest.mark.parametrize(
    "damage",
    [
        lambda data: b"",
        lambda data: b"not an entry",
        lambda data: data[: data.index(b"\n") // 2],  # cut inside the header
        lambda data: data[:-3],  # a truncated body
        lambda data: data[:-1] + b"?",  # a changed byte
        lambda data: b"[1, 2]\n" + data.split(b"\n", 1)[1],  # a header that is no object
        lambda data: b"{\xff}\n",
        lambda data: b"anno-list-1\n" + b"0" * 64 + b"\n",  # the list cache's older layout
    ],
    ids=["empty", "magic", "header-cut", "body-cut", "byte", "not-object", "not-utf8", "old-layout"],
)
def test_a_damaged_file_is_a_miss_is_deleted_and_is_built_again(entry: Path, damage):
    keptstore.write(entry, KIND, KEY, VALUE)
    entry.write_bytes(damage(entry.read_bytes()))
    assert keptstore.read(entry, KIND, KEY) is None
    assert not entry.exists()
    assert keptstore.fetch(entry, KIND, KEY, lambda: VALUE) == VALUE
    assert keptstore.read(entry, KIND, KEY) == VALUE


@pytest.mark.parametrize(
    ("kind", "key"),
    [
        (replace(KIND, format=4), KEY),
        (replace(KIND, name="t-other"), KEY),
        (KIND, replace(KEY, inputs="inputs-2")),
        (KIND, replace(KEY, game="anno1800")),
        (KIND, replace(KEY, install="def")),
        (KIND, replace(KEY, build="build-2")),
        (KIND, replace(KEY, settings=(("language", "ger"),))),
        (KIND, replace(KEY, pack="1.1")),
    ],
    ids=["format", "kind", "inputs", "game", "install", "build", "settings", "pack"],
)
def test_an_entry_made_for_another_kind_or_key_is_a_miss(entry: Path, kind, key):
    keptstore.write(entry, KIND, KEY, VALUE)
    assert keptstore.read(entry, kind, key) is None
    assert not entry.exists()


def _crafted(entry: Path, kind: keptstore.SKind, coding: str, body: bytes) -> None:
    """An entry whose header and digest are right, around a body someone else wrote."""
    keptstore.write(entry, kind, KEY, VALUE)
    header = json.loads(entry.read_bytes().split(b"\n", 1)[0])
    header.update(body=coding, sha256=hashlib.sha256(body).hexdigest())
    entry.write_bytes(json.dumps(header).encode() + b"\n" + body)


class _CRunsCode:
    def __init__(self, mark: Path) -> None:
        self.mark = mark

    def __reduce__(self):
        return (os.mkdir, (str(self.mark),))


def test_a_pickle_that_names_code_is_refused_and_runs_nothing(entry: Path, tmp_path: Path):
    mark = tmp_path / "was-run"
    hostile = pickle.dumps(_CRunsCode(mark))
    with pytest.raises(keptstore.CKeptError, match="may not name a class"):
        keptstore.load_plain(hostile)
    _crafted(entry, PICKLED, "pickle", hostile)
    assert keptstore.read(entry, PICKLED, KEY) is None
    assert not mark.exists() and not entry.exists()


@pytest.mark.parametrize("value", [Path("a"), {"a": {1, 2}, "b": frozenset([1])}], ids=["class", "builtin-by-opcode"])
def test_the_restricted_pickle_takes_plain_containers_only(value):
    body = pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL)
    if isinstance(value, Path):
        with pytest.raises(keptstore.CKeptError):
            keptstore.load_plain(body)
    else:
        assert keptstore.load_plain(body) == value


@pytest.mark.parametrize(
    ("kind", "coding", "body"),
    [
        (KIND, "pickle", pickle.dumps([1])),  # a JSON kind is never unpickled
        (PICKLED, "pickle", b"\x80\x05garbage"),
        (KIND, "json", b"{"),
        (KIND, "json.gz", b"not gzip"),
        (KIND, "msgpack", b"x"),
    ],
    ids=["pickle-for-json-kind", "bad-pickle", "bad-json", "bad-gzip", "unknown"],
)
def test_a_body_that_does_not_decode_is_a_miss(entry: Path, kind, coding, body):
    _crafted(entry, kind, coding, body)
    assert keptstore.read(entry, kind, KEY) is None


def test_a_bypassed_cache_builds_every_time_and_writes_nothing(entry: Path, monkeypatch):
    monkeypatch.setenv("ANNO2070_NO_CACHE", "1")
    assert keptstore.fetch(entry, KIND, KEY, lambda: VALUE) == VALUE
    assert not entry.exists()


def test_the_registry_holds_one_kind_per_name():
    kind = keptstore.register(keptstore.SKind("t-registered", 1, "install", True, "indexes"))
    assert keptstore.register(replace(kind)) == kind and kind in keptstore.kinds()
    with pytest.raises(keptstore.CKeptError):
        keptstore.register(replace(kind, format=2))


# Claim and wait


def test_a_second_caller_waits_for_the_first_ones_build(entry: Path):
    building, go, waited = threading.Event(), threading.Event(), threading.Event()
    made: dict[str, object] = {}

    def slow():
        building.set()
        assert go.wait(5)
        return VALUE

    def never():
        raise AssertionError("the second caller built it as well")

    first = threading.Thread(target=lambda: made.update(first=keptstore.fetch(entry, KIND, KEY, slow, wait=QUICK)))
    first.start()
    assert building.wait(5)
    second = threading.Thread(
        target=lambda: made.update(second=keptstore.fetch(entry, KIND, KEY, never, wait=QUICK, on_wait=waited.set))
    )
    second.start()
    assert waited.wait(5)
    go.set()
    first.join(5)
    second.join(5)
    assert made == {"first": VALUE, "second": VALUE}


def test_an_entry_denied_for_a_moment_is_waited_for_not_built_again(entry: Path, monkeypatch):
    keptstore.write(entry, KIND, KEY, VALUE)
    real, denied = Path.read_bytes, []

    def read_bytes(self):
        if self == entry and len(denied) < 2:  # a virus scanner or a replace in flight holds the file
            denied.append(1)
            raise PermissionError(13, "denied")
        return real(self)

    monkeypatch.setattr(keptstore, "BUSY_PAUSE_S", 0.001)
    monkeypatch.setattr(Path, "read_bytes", read_bytes)

    def never():
        raise AssertionError("an entry that was there was built again")

    assert keptstore.fetch(entry, KIND, KEY, never, wait=QUICK) == VALUE
    assert len(denied) == 2


def test_a_file_that_stays_denied_is_a_miss_in_the_end(entry: Path, monkeypatch):
    keptstore.write(entry, KIND, KEY, VALUE)

    def denied(self):
        raise PermissionError(13, "denied")

    monkeypatch.setattr(keptstore, "BUSY_PAUSE_S", 0.001)
    monkeypatch.setattr(Path, "read_bytes", denied)
    assert keptstore.read(entry, KIND, KEY) is None
    monkeypatch.undo()
    assert entry.exists()  # not deleted: it is not the file that is damaged


def test_a_claim_denied_for_a_moment_is_a_claim_held_by_another_not_an_unwritable_folder(entry: Path, monkeypatch):
    claim = _claim_of(entry)
    assert buildcache.claim(keptstore.CLAIMS, claim, 60.0)  # the other process's
    other = threading.Timer(
        0.3, lambda: (keptstore.write(entry, KIND, KEY, VALUE), buildcache.release(keptstore.CLAIMS, claim))
    )
    real, denied = buildcache.claim, []

    def claim_denied(namespace, key, stale_s):
        if len(denied) < 2:
            denied.append(1)
            raise PermissionError(5, "denied")
        return real(namespace, key, stale_s)

    def never():
        raise AssertionError("built without the claim while another process was building")

    monkeypatch.setattr(keptstore, "BUSY_PAUSE_S", 0.001)
    monkeypatch.setattr(buildcache, "claim", claim_denied)
    other.start()
    try:
        assert keptstore.fetch(entry, KIND, KEY, never, wait=QUICK) == VALUE
    finally:
        other.join()
    assert len(denied) == 2


def test_a_claim_denied_for_good_builds_without_one(entry: Path, monkeypatch):
    def claim_denied(namespace, key, stale_s):
        raise PermissionError(5, "denied")

    monkeypatch.setattr(keptstore, "BUSY_PAUSE_S", 0.001)
    monkeypatch.setattr(buildcache, "claim", claim_denied)
    assert keptstore.fetch(entry, KIND, KEY, lambda: VALUE, wait=QUICK) == VALUE


def test_two_windows_in_two_processes_build_an_entry_once(entry: Path, tmp_path: Path):
    marker, child = tmp_path / "built.txt", Path(keptfakes.__file__)
    environment = {**os.environ, "ANNO2070_CACHE": str(tmp_path / "cache")}
    command = [sys.executable, "-P", str(child), str(entry), str(marker), "30"]  # -P: no script folder on the path
    first = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, text=True)
    deadline = time.monotonic() + 30
    while not marker.exists() and time.monotonic() < deadline:  # the first window is building
        time.sleep(0.02)
    second = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, text=True)
    said = [process.communicate(timeout=60)[0].strip() for process in (first, second)]
    assert said == ["first True", "waited True"]  # the second window waited and read what the first made
    assert marker.read_text(encoding="utf-8").splitlines() == ["built"]  # built once
    assert keptstore.read(entry, keptfakes.KIND, keptfakes.KEY) == keptfakes.VALUE


def test_a_second_window_takes_over_from_a_first_that_died_while_building(entry: Path, tmp_path: Path):
    marker, child = tmp_path / "built.txt", Path(keptfakes.__file__)
    environment = {**os.environ, "ANNO2070_CACHE": str(tmp_path / "cache")}
    command = [sys.executable, "-P", str(child), str(entry), str(marker), "30"]
    dying = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, text=True)
    deadline = time.monotonic() + 30
    while not marker.exists() and time.monotonic() < deadline:
        time.sleep(0.02)
    dying.kill()  # the claim file stays, its holder is gone
    dying.communicate(timeout=30)
    claim = _claim_of(entry)
    assert not buildcache.claim(keptstore.CLAIMS, claim, 3600.0)  # still held: nobody has refreshed it
    stale = keptstore.SWait(timeout_s=60.0, stale_s=0.2, poll_s=0.02)
    time.sleep(0.4)  # longer than a claim lives without a refresh
    assert keptstore.fetch(entry, keptfakes.KIND, keptfakes.KEY, lambda: keptfakes.VALUE, wait=stale) == keptfakes.VALUE


def test_a_claim_whose_owner_died_is_taken_over_after_its_timeout(entry: Path):
    claim = _claim_of(entry)
    assert buildcache.claim(keptstore.CLAIMS, claim, 60.0)  # taken, never released and never refreshed
    started = time.monotonic()
    wait = keptstore.SWait(timeout_s=30.0, stale_s=0.3, poll_s=0.02)
    assert keptstore.fetch(entry, KIND, KEY, lambda: VALUE, wait=wait) == VALUE
    assert time.monotonic() - started < 10
    assert buildcache.claim(keptstore.CLAIMS, claim, 60.0)  # released after the build


def test_a_claim_that_never_ends_is_waited_for_no_longer_than_the_timeout(entry: Path):
    claim = _claim_of(entry)
    assert buildcache.claim(keptstore.CLAIMS, claim, 60.0)
    waits = []
    wait = keptstore.SWait(timeout_s=0.2, stale_s=60.0, poll_s=0.02)
    assert keptstore.fetch(entry, KIND, KEY, lambda: VALUE, wait=wait, on_wait=lambda: waits.append(1)) == VALUE
    assert waits == [1]
    assert not buildcache.claim(keptstore.CLAIMS, claim, 60.0)  # the other's claim is left alone


def test_a_long_build_keeps_its_claim(entry: Path):
    wait = keptstore.SWait(timeout_s=5.0, stale_s=0.4, poll_s=0.02)
    taken = []

    def slow():
        time.sleep(1.0)  # longer than a claim lives without a refresh
        taken.append(buildcache.claim(keptstore.CLAIMS, _claim_of(entry), wait.stale_s))
        return VALUE

    keptstore.fetch(entry, KIND, KEY, slow, wait=wait)
    assert taken == [False]


def test_a_failed_build_gives_the_claim_back(entry: Path):
    def fails():
        raise OSError("disk")

    with pytest.raises(OSError, match="disk"):
        keptstore.fetch(entry, KIND, KEY, fails, wait=QUICK)
    assert buildcache.claim(keptstore.CLAIMS, _claim_of(entry), 60.0)


# The cleanup rule


def _seen(build: str, written_s: float, install: str = "a", game: str = "anno117") -> keptstore.SBuildSeen:
    return keptstore.SBuildSeen(game, install, build, written_s)


def test_the_cleanup_rule_keeps_the_current_and_one_previous_build_per_game_and_install():
    seen = [_seen("1", 10), _seen("2", 20), _seen("3", 30), _seen("4", 40), _seen("4", 5)]
    seen += [_seen("old", 1, install="b"), _seen("only", 1, game="anno1800")]
    assert [entry.build for entry in keptstore.superseded_builds(seen)] == ["2", "1"]


def test_the_current_build_is_kept_even_when_it_is_not_the_newest_written():
    seen = [_seen("1", 10), _seen("2", 20), _seen("3", 30)]
    gone = keptstore.superseded_builds(seen, {("anno117", "a"): "1"})
    assert [entry.build for entry in gone] == ["2"]


def test_the_cleanup_rule_of_nothing_is_nothing():
    assert keptstore.superseded_builds([]) == []
