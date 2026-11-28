"""The backends' device probes run once a process, and OpenGL's only when asked for (viewer-performance.md "Built: the
open's probes"). No GPU: ``available`` is faked."""

import pytest

pytest.importorskip("PySide6")

from annotoolbox.render import rhiview


@pytest.fixture
def probed(monkeypatch):
    """``available`` faked: Direct3D 12 and Vulkan there, the rest not; the calls it saw are the list."""
    calls = []

    def available(name):
        calls.append(name)
        return name in ("d3d12", "vulkan")

    rhiview.reset_probes()
    monkeypatch.setattr(rhiview, "available", available)
    monkeypatch.setattr(rhiview, "blocked", lambda name: "")
    yield calls
    rhiview.reset_probes()


def test_a_backend_is_probed_once_however_often_the_list_is_asked_for(probed):
    first = rhiview.offered()
    assert first == ["gl", "d3d12", "vulkan"] and rhiview.offered() == first
    assert sorted(probed) == ["d3d11", "d3d12", "opengl", "vulkan"]  # each once


def test_the_list_without_opengl_does_not_probe_it(probed):
    assert rhiview.offered(with_opengl=False) == ["gl", "d3d12", "vulkan"]
    assert "opengl" not in probed


def test_warming_probes_the_devices_a_worker_can_and_leaves_opengl_for_the_window(probed):
    rhiview.warm_probes()
    assert sorted(probed) == ["d3d11", "d3d12", "vulkan"]
    rhiview.offered()
    assert sorted(probed) == ["d3d11", "d3d12", "opengl", "vulkan"]  # warm ones not asked again


def test_a_probe_that_raises_counts_as_no_backend_and_is_not_asked_again(monkeypatch):
    calls = []

    def available(name):
        calls.append(name)
        raise OSError("no driver")

    rhiview.reset_probes()
    monkeypatch.setattr(rhiview, "available", available)
    assert not rhiview._has_d3d12() and not rhiview._has_d3d12()
    assert calls == ["d3d12"]
    rhiview.reset_probes()


def test_resetting_the_probes_asks_the_machine_again(probed):
    rhiview.offered(with_opengl=False)
    rhiview.reset_probes()
    rhiview.offered(with_opengl=False)
    assert probed.count("d3d12") == 2
