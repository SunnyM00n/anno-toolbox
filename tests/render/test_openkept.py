"""What a warm open keeps (``render.openkept``): an effect's digest and the water's decoded maps come from the build
cache for the same files and are made afresh for a changed one; a damaged entry is a miss; the verify switch raises on
a kept answer that differs; without the switch nothing is read or written."""

from __future__ import annotations

import numpy as np
import pytest

from annotoolbox.formats import fxeffect
from annotoolbox.infra import buildcache
from annotoolbox.render import openkept

FX = "data/shaders/fx/demo.fx"
FILES = {
    FX: b'#include "common.fxh"\nfloat4 a;\n',
    "data/shaders/fx/common.fxh": b"float4 b;\n",
    fxeffect.INTRINSICS: b"float4 c;\n",
}


def _read_of(files: dict):
    return files.get


class CountedMake:
    """``make`` that counts its calls."""

    def __init__(self, answer=("digest", True)) -> None:
        self.m_calls, self.m_answer = 0, answer

    def __call__(self):
        self.m_calls += 1
        return self.m_answer


def test_without_the_switch_the_answer_is_made_each_time_and_nothing_is_kept(monkeypatch):
    monkeypatch.delenv(openkept.DIGEST_ENV, raising=False)
    make = CountedMake()
    for _ in range(2):
        assert openkept.kept_digest(_read_of(FILES), FX, "head", "marker", make) == ("digest", True)
    assert make.m_calls == 2 and not (buildcache.root() / openkept.DIGEST_NAMESPACE).exists()


def test_a_kept_digest_is_read_back_and_a_changed_include_makes_a_new_one(monkeypatch):
    monkeypatch.setenv(openkept.DIGEST_ENV, "1")
    make = CountedMake()
    assert openkept.kept_digest(_read_of(FILES), FX, "head", "marker", make) == ("digest", True)
    assert openkept.kept_digest(_read_of(FILES), FX, "head", "marker", make) == ("digest", True)
    assert make.m_calls == 1  # the second came from the build cache
    changed = {**FILES, "data/shaders/fx/common.fxh": b"float4 b2;\n"}
    openkept.kept_digest(_read_of(changed), FX, "head", "marker", make)
    openkept.kept_digest(_read_of(FILES), FX, "other header", "marker", make)
    openkept.kept_digest(_read_of(FILES), FX, "head", "other marker", make)
    assert make.m_calls == 4  # an include, the descriptions' header and the marker each key a new entry


def test_a_missing_include_is_part_of_the_key(monkeypatch):
    monkeypatch.setenv(openkept.DIGEST_ENV, "1")
    make = CountedMake()
    without = {key: value for key, value in FILES.items() if key != "data/shaders/fx/common.fxh"}
    openkept.kept_digest(_read_of(without), FX, "head", "marker", make)
    openkept.kept_digest(_read_of(FILES), FX, "head", "marker", make)
    assert make.m_calls == 2


def test_a_damaged_digest_entry_is_a_miss(monkeypatch):
    monkeypatch.setenv(openkept.DIGEST_ENV, "1")
    key = openkept.digest_key(_read_of(FILES), FX, "head", "marker")
    for blob in (b"not json", b"[1, 2]", b'{"digest": 5, "marked": true}', b'{"digest": "x"}'):
        buildcache.put(openkept.DIGEST_NAMESPACE, key, blob)
        make = CountedMake()
        assert openkept.kept_digest(_read_of(FILES), FX, "head", "marker", make) == ("digest", True)
        assert make.m_calls == 1


def test_verify_raises_where_the_kept_digest_differs_from_the_made_one(monkeypatch):
    monkeypatch.setenv(openkept.DIGEST_ENV, "1")
    openkept.kept_digest(_read_of(FILES), FX, "head", "marker", CountedMake(("old", False)))
    monkeypatch.setenv(openkept.VERIFY_ENV, "1")
    with pytest.raises(openkept.CKeptMismatch):
        openkept.kept_digest(_read_of(FILES), FX, "head", "marker", CountedMake(("new", False)))
    make = CountedMake(("old", False))
    assert openkept.kept_digest(_read_of(FILES), FX, "head", "marker", make) == ("old", False)
    assert make.m_calls == 1  # verifying builds the answer as well


def _map() -> np.ndarray:
    return np.arange(2 * 3 * 4, dtype=np.float32).reshape(2, 3, 4) / 7.0


def test_a_kept_map_reads_back_equal_and_a_changed_file_is_decoded_again(monkeypatch):
    monkeypatch.setenv(openkept.WATER_MAPS_ENV, "1")
    calls = []

    def decode() -> np.ndarray:
        calls.append(1)
        return _map()

    first = openkept.kept_float_level("foam.dds", b"bytes", decode)
    again = openkept.kept_float_level("foam.dds", b"bytes", decode)
    assert len(calls) == 1 and again.dtype == np.float32 and again.tobytes() == first.tobytes() == _map().tobytes()
    assert again.shape == (2, 3, 4) and again.flags.writeable
    openkept.kept_float_level("foam.dds", b"other bytes", decode)
    assert len(calls) == 2


def test_without_the_switch_a_map_is_decoded_each_time(monkeypatch):
    monkeypatch.delenv(openkept.WATER_MAPS_ENV, raising=False)
    calls = []
    for _ in range(2):
        openkept.kept_float_level("foam.dds", b"bytes", lambda: calls.append(1) or _map())
    assert len(calls) == 2


def test_a_damaged_map_entry_is_a_miss_and_verify_raises_on_a_difference(monkeypatch):
    monkeypatch.setenv(openkept.WATER_MAPS_ENV, "1")
    key = openkept.maps_key("foam.dds", b"bytes")
    calls = []
    for blob in (b"", b"short", b"F32A" + bytes(8) + b"x", b"XXXX" + bytes(8)):
        buildcache.put(openkept.MAPS_NAMESPACE, key, blob)
        calls.clear()
        got = openkept.kept_float_level("foam.dds", b"bytes", lambda: calls.append(1) or _map())
        assert calls == [1] and got.tobytes() == _map().tobytes()
    monkeypatch.setenv(openkept.VERIFY_ENV, "1")
    with pytest.raises(openkept.CKeptMismatch):
        openkept.kept_float_level("foam.dds", b"bytes", lambda: _map() + 1.0)


def test_the_digests_key_follows_the_include_code_and_the_intrinsics_includes(monkeypatch):
    """An edit to ``fxeffect`` (the include rules, the rewrites) or to a file the intrinsics header includes is a new
    key, not a stale hit."""
    files = {**FILES, fxeffect.INTRINSICS: b'#include "more.fxh"\nfloat4 c;\n', "data/shaders/include/more.fxh": b"a\n"}
    key = openkept.digest_key(_read_of(files), FX, "head", "marker")
    changed = {**files, "data/shaders/include/more.fxh": b"b\n"}
    assert openkept.digest_key(_read_of(changed), FX, "head", "marker") != key
    real = buildcache.code_version
    monkeypatch.setattr(buildcache, "code_version", lambda *modules: "other" + real(*modules))
    assert openkept.digest_key(_read_of(files), FX, "head", "marker") != key


def test_the_maps_key_follows_the_decoders_code(monkeypatch):
    monkeypatch.setenv(openkept.WATER_MAPS_ENV, "1")
    calls = []
    openkept.kept_float_level("foam.dds", b"bytes", lambda: calls.append(1) or _map())
    real = buildcache.code_version
    monkeypatch.setattr(buildcache, "code_version", lambda *modules: "other" + real(*modules))
    openkept.kept_float_level("foam.dds", b"bytes", lambda: calls.append(1) or _map())
    assert len(calls) == 2  # decoded again: a changed decoder is not read from the old entry
