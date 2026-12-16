"""The viewer's native path's device side (``viewer.nativeholder``): when it may be tried, and that a failure turns off
this viewer's path alone, said once."""

from types import SimpleNamespace

import pytest

from annotoolbox.render import nativegpu
from annotoolbox.viewer import nativeholder


class _Rhi:
    def __init__(self, backend: str = "D3D12") -> None:
        self.backend = backend

    def backendName(self) -> str:
        return self.backend


def _owner(backend: str = "D3D12"):
    said = []
    renderer = SimpleNamespace(m_ctx=SimpleNamespace(m_rhi=_Rhi(backend)), say=said.append, m_files=None)
    return SimpleNamespace(m_renderer=renderer, said=said), said


@pytest.fixture(autouse=True)
def _module_there(monkeypatch):
    monkeypatch.setattr(nativegpu, "available", lambda: True)
    monkeypatch.setattr(nativegpu, "wanted", lambda: True)


def test_the_path_is_possible_on_direct3d_12_with_the_module_and_says_why_not_otherwise(monkeypatch):
    assert nativeholder.is_possible(_Rhi()) == ""
    assert "Direct3D 12" in nativeholder.is_possible(_Rhi("D3D11"))
    assert "Direct3D 12" in nativeholder.is_possible(None)
    monkeypatch.setattr(nativegpu, "wanted", lambda: False)
    assert "switched off" in nativeholder.is_possible(_Rhi())
    monkeypatch.setattr(nativegpu, "available", lambda: False)
    monkeypatch.setattr(nativegpu, "reason", lambda: "not built")
    assert nativeholder.is_possible(_Rhi()) == "not built"


def test_a_device_the_module_refuses_turns_off_this_viewers_path_alone_and_says_so_once(monkeypatch):
    owner, said = _owner()
    refused = []
    monkeypatch.setattr(nativegpu, "failed", refused.append)  # the app-wide flag: must stay untouched
    monkeypatch.setattr(nativegpu, "attach", lambda rhi: (_ for _ in ()).throw(RuntimeError("no tier 2")))
    holder = nativeholder.CNativeHolder(owner)
    assert holder.ready() is False and "no tier 2" in holder.m_failed
    assert holder.ready() is False  # off for good: not tried again, not said again
    assert len(said) == 1 and refused == []


def test_another_backend_fails_without_touching_the_device(monkeypatch):
    owner, said = _owner("D3D11")
    monkeypatch.setattr(nativegpu, "attach", lambda rhi: pytest.fail("attached on Direct3D 11"))
    holder = nativeholder.CNativeHolder(owner)
    assert holder.ready() is False and holder.m_failed and len(said) == 1


def test_the_shaders_are_waited_for_while_the_source_reads(monkeypatch):
    owner, _said = _owner()
    owner._ready = lambda: None
    monkeypatch.setattr(nativegpu, "attach", lambda rhi: SimpleNamespace(shader_model=0x62, binding_tier=2))
    monkeypatch.setattr(nativeholder.nativecompute, "CHandover", lambda device, rhi: SimpleNamespace())
    holder = nativeholder.CNativeHolder(owner)
    assert holder.ready() is False and holder.m_failed == "" and holder.m_device is not None


def test_a_failed_shader_read_is_this_viewers_failure(monkeypatch):
    owner, said = _owner()
    owner._ready = lambda: SimpleNamespace(m_compiler=None)
    owner.m_sources = SimpleNamespace(get=lambda job, make: OSError("cache unreadable"))
    owner.m_renderer.m_files = SimpleNamespace(m_files=object())
    monkeypatch.setattr(nativegpu, "attach", lambda rhi: SimpleNamespace(shader_model=0x62, binding_tier=2))
    monkeypatch.setattr(nativeholder.nativecompute, "CHandover", lambda device, rhi: SimpleNamespace())
    holder = nativeholder.CNativeHolder(owner)
    assert holder.ready() is False and "cache unreadable" in holder.m_failed and len(said) == 1
