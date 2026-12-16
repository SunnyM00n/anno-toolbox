"""The game's compute shaders on QRhi's list (render/nativeforeign): a dispatch made once into the module's step and
replayed while the resources it binds are the same objects."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from annotoolbox.render import nativeforeign, nativegpu


class FakeResource:
    def __init__(self, native: int) -> None:
        self.native = native


class FakeModule:
    def __init__(self) -> None:
        self.made: list = []

    def step(self, pipeline, sets, uses):
        self.made.append((pipeline, sets, uses))
        return len(self.made)


def _kernel(monkeypatch) -> tuple[nativeforeign.CForeignKernel, FakeModule]:
    module = FakeModule()
    monkeypatch.setattr(nativegpu, "require", lambda: module)
    kernel = object.__new__(nativeforeign.CForeignKernel)
    kernel.m_names, kernel.m_tables, kernel.m_steps, kernel.m_pipeline = ("depth", "lit"), ("cbTest",), {}, "pipeline"
    kernel.resolve = lambda named: {"depth": named["depth"], "lit": named["lit"]}
    kernel.sets = lambda _slot, _resolved, _buffers: ["set"]
    kernel.uses = lambda resolved: [
        (resolved["depth"], nativeforeign.SHADER_READ),
        (resolved["lit"], nativeforeign.UNORDERED),
    ]
    return kernel, module


def test_a_dispatch_is_made_once_and_again_only_when_a_resource_is_another_object(monkeypatch):
    kernel, module = _kernel(monkeypatch)
    depth, lit, other, constants = FakeResource(1), FakeResource(2), FakeResource(3), SimpleNamespace()
    first = kernel.step(0, {"depth": depth, "lit": lit}, {"cbTest": constants})
    again = kernel.step(0, {"depth": depth, "lit": lit}, {"cbTest": constants})  # a frame's own dicts, the same objects
    assert first == again == 1 and len(module.made) == 1
    assert module.made[0] == ("pipeline", ["set"], [(1, nativeforeign.SHADER_READ), (2, nativeforeign.UNORDERED)])
    assert kernel.step(0, {"depth": depth, "lit": other}, {"cbTest": constants}) == 2  # another target
    assert kernel.step(0, {"depth": depth, "lit": other}, {"cbTest": SimpleNamespace()}) == 3  # another constant buffer


def test_each_slot_keeps_its_own_dispatch(monkeypatch):
    kernel, module = _kernel(monkeypatch)
    named, constants = {"depth": FakeResource(1), "lit": FakeResource(2)}, {"cbTest": SimpleNamespace()}
    for slot in (0, 1, 0, 1):
        kernel.step(slot, named, constants)
    assert len(module.made) == 2


class FakeDevice:
    def __init__(self) -> None:
        self.calls: list = []

    def defer_submits(self, on: bool) -> None:
        self.calls.append(on)


def _attached(monkeypatch, device) -> object:
    rhi = SimpleNamespace(backendName=lambda: "D3D12")
    monkeypatch.setattr(nativegpu, "qrhi_handles", lambda _rhi: (7, 8))
    monkeypatch.setitem(nativegpu._g_state, "attached", {7: device})
    return rhi


def test_a_frames_submits_are_kept_while_its_passes_replay_and_sent_after_even_when_one_raises(monkeypatch):
    device = FakeDevice()
    rhi = _attached(monkeypatch, device)
    with nativegpu.deferred(rhi):
        assert device.calls == [True]
    assert device.calls == [True, False]
    with pytest.raises(RuntimeError), nativegpu.deferred(rhi):
        raise RuntimeError("a pass that did not draw")
    assert device.calls == [True, False, True, False]


def test_submits_are_not_kept_for_a_device_not_attached_another_backend_or_when_switched_off(monkeypatch):
    device = FakeDevice()
    rhi = _attached(monkeypatch, device)
    with nativegpu.deferred(SimpleNamespace(backendName=lambda: "OpenGLES2")):
        pass  # another backend's handles are laid out otherwise: never read
    monkeypatch.setattr(nativegpu, "qrhi_handles", lambda _rhi: (9, 8))  # a device the module was never attached to
    with nativegpu.deferred(rhi):
        pass
    monkeypatch.setattr(nativegpu, "qrhi_handles", lambda _rhi: (7, 8))
    monkeypatch.setenv(nativegpu.DEFER_ENV, "0")
    with nativegpu.deferred(rhi):
        pass
    assert device.calls == []


def test_a_recorded_dispatch_hands_its_step_and_groups_to_the_recording(monkeypatch):
    kernel, _module = _kernel(monkeypatch)
    calls = []
    recording = SimpleNamespace(dispatch=lambda step, groups: calls.append((step, groups)))
    kernel.record(
        recording, 0, {"depth": FakeResource(1), "lit": FakeResource(2)}, {"cbTest": SimpleNamespace()}, (4, 3, 1)
    )
    assert calls == [(1, (4, 3, 1))]
