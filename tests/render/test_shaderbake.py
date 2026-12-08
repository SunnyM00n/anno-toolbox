"""The shader bake (render/shaderbake): what it makes of a compile's answer."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from annotoolbox.infra.dxc import SCompiled
from annotoolbox.render import shaderbake


class FakeCompiler:
    def __init__(self, answer: SCompiled) -> None:
        self.answer = answer

    def compile(self, *arguments, **options) -> SCompiled:
        return self.answer


def test_a_compile_is_kept_when_it_worked_and_given_up_when_it_failed(monkeypatch):
    kept = []
    monkeypatch.setattr(shaderbake.buildcache, "put", lambda space, key, data: kept.append((key, data)))
    worked = FakeCompiler(SCompiled(True, b"code", ""))
    assert shaderbake._compile_dxbc(worked, "key", b"x", "main", "ps_5_0") == b"code" and kept == [("key", b"code")]
    failed = FakeCompiler(SCompiled(False, b"", "error"))
    assert shaderbake._compile_dxbc(failed, "other", b"x", "main", "ps_5_0") is None and len(kept) == 1
