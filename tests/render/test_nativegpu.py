"""The native backend's Direct3D 12 layer (render/nativelayout, nativegpu; native/d3d12): the binding plan from a
pass's reflections, the vertex input from a shader's signature, the module's loading, and with the module built the
layer itself on Windows' software rasteriser and the game's shipped tone map drawn on both routes of step 0."""

from __future__ import annotations

import os
import struct
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from tests.render.renderfakes import FakeBinding, FakeReflection, native_module

from annotoolbox.infra.dxc import SConstantBuffer
from annotoolbox.render import nativegpu, nativelayout


def test_the_plan_lays_a_pass_out_by_space_with_its_bindless_ranges_and_root_constants():
    vs = FakeReflection([FakeBinding("cbPerFrame", "cbuffer", 0), FakeBinding("cModelInstanceDataBuffer", "structured", 55),
            FakeBinding("cbModel", "cbuffer", 1, space=1024), FakeBinding("cbDrawCallIndex", "cbuffer", 2, space=1024)],
           [SConstantBuffer("cbModel", 192), SConstantBuffer("cbDrawCallIndex", 16)])  # fmt: skip
    ps = FakeReflection([FakeBinding("cbPerFrame", "cbuffer", 0), FakeBinding("cBlueNoiseTex", "texture", 14), FakeBinding("cLinearClampCmpSampler", "sampler", 11),
            FakeBinding("cTextureAtlas", "texture", 0, space=1), FakeBinding("cTextureFeedback", "uav_rwbyteaddress", 2, space=1),
            FakeBinding("cBindlessTextures", "texture", 3, count=0, space=1)])  # fmt: skip
    plan = nativelayout.SBindingPlan.of([vs, ps])
    assert [(s.space, s.is_bindless) for s in plan.layouts] == [(0, False), (1, False), (1, True), (1024, False)]
    assert plan.layouts[0].tuples() == [
        ("cbuffer", 0, 1),
        ("sampler", 11, 1),
        ("structured", 55, 1),
        ("texture", 14, 1),
    ]
    assert plan.layouts[1].tuples() == [("rwraw", 2, 1), ("texture", 0, 1)]
    assert plan.layouts[2].tuples() == [("texture", 3, 0)]  # the unbounded range: a table of its own
    # the draw's index becomes the push constants; the model's 192 bytes stay a root constant buffer
    assert plan.push.name == "cbDrawCallIndex" and plan.layouts[3].tuples() == [("volatile", 1, 1), ("push", 2, 16)]
    assert plan.samplers == {(0, 11): "cLinearClampCmpSampler"}
    assert plan.index(1, 3) == 2 and plan.index(1024) == 3


def test_too_many_layouts_are_refused():
    many = FakeReflection([FakeBinding(f"t{s}", "texture", 0, space=s) for s in range(9)])
    with pytest.raises(ValueError, match="binding layouts"):
        nativelayout.SBindingPlan.of([many])


def test_the_engines_samplers_follow_their_names():
    cmp = nativelayout.sampler_state("cLinearClampCmpSampler")
    assert cmp["compare"] == "greater_equal" and cmp["address"] == "clamp" and cmp["filter"] == "linear"
    assert nativelayout.sampler_state("cPointWrapSampler")["filter"] == "point_mip_linear"
    assert nativelayout.sampler_state("cAnisoWrapSampler")["filter"] == "aniso"


def _container(elements: list[tuple[str, int, int, int, int]]) -> bytes:
    """A DXBC container with an ``ISG1`` part of (semantic, index, register, component type, mask)."""
    head, names = bytearray(struct.pack("<II", len(elements), 8)), bytearray()
    table = 8 + 32 * len(elements)
    rows = bytearray()
    for name, index, reg, comp, mask in elements:
        rows += struct.pack("<6IB3x", 0, table + len(names), index, 0, comp, reg, mask)
        rows += bytes(4)  # the row's minimum precision
        names += name.encode() + b"\0"
    part = bytes(head + rows + names)
    body = b"ISG1" + struct.pack("<I", len(part)) + part
    return b"DXBC" + bytes(16) + struct.pack("<III", 1, 36 + len(body), 1) + struct.pack("<I", 36) + body


def test_the_vertex_input_is_read_from_the_shaders_signature_and_laid_over_the_mesh():
    inputs = nativelayout.signature(_container([("POSITION", 0, 0, 3, 7), ("TEXCOORD", 1, 1, 3, 3),
                                                ("COLOR", 0, 2, 3, 15), ("SV_VertexID", 0, 3, 1, 1)]))  # fmt: skip
    assert [(i.semantic, i.index, i.width) for i in inputs] == [("POSITION", 0, 3), ("TEXCOORD", 1, 2), ("COLOR", 0, 4),
                                                                 ("SV_VertexID", 0, 1)]  # fmt: skip
    # the mesh: a half-float position, two texture coordinates; no colour
    mesh = [(0, 6, 4, 0), (4, 6, 2, 8), (4, 6, 2, 12)]
    elements, fill = nativelayout.input_elements(mesh, inputs, 16)
    assert elements[0] == ("POSITION", 0, "RGBA16_FLOAT", 0, 0, 16, False)
    assert elements[1] == ("TEXCOORD", 1, "RG16_FLOAT", 0, 12, 16, False)  # the second one, by its index
    assert elements[2] == ("COLOR", 0, "RGBA8_UNORM", nativelayout.FILL_SLOT, 0, 0, False) and fill == bytes([255] * 4)
    floats, stride = nativelayout.float_elements(inputs)
    assert stride == 36 and floats[1] == ("TEXCOORD", 1, "RG32_FLOAT", 0, 12, 36, False)


def _fake_module(monkeypatch, version):
    fake = SimpleNamespace(version=lambda: version) if version is not None else SimpleNamespace()
    monkeypatch.setattr(nativegpu, "_g_state", {})
    monkeypatch.delenv(nativegpu.ENV, raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setitem(sys.modules, "annotoolbox.render._nativegpu", fake)
    monkeypatch.setattr(nativegpu.__package__ and sys.modules[nativegpu.__package__], "_nativegpu", fake, raising=False)
    return fake


def test_a_module_of_the_version_this_code_calls_loads(monkeypatch):
    fake = _fake_module(monkeypatch, nativegpu.MODULE_VERSION)
    assert nativegpu.load() is fake and nativegpu.reason() == ""


@pytest.mark.parametrize("built", ["0.2.0", None])
def test_an_older_module_is_refused_with_the_rebuild_as_the_reason(monkeypatch, built):
    """A source checkout with an old ``.pyd`` lacks what the native parts call: the view falls back as on any load failure."""
    _fake_module(monkeypatch, built)
    assert nativegpu.load() is None
    assert "rebuild the native module (scripts/build_native.py)" in nativegpu.reason()
    assert nativegpu.MODULE_VERSION in nativegpu.reason()


@pytest.mark.parametrize(
    ("qt", "off"), [("6.5.3", True), ("6.6.0", False), ("6.12.1", False), ("6.13.0", True), ("7.0.0", True)]
)
def test_a_qt_outside_the_versions_the_virtual_table_calls_were_checked_for_switches_the_native_path_off(
    monkeypatch, caplog, qt, off
):
    """``interop.cpp`` calls QRhi's objects through their virtual tables: a Qt that may have moved a slot gets the
    plain path, with one log line and the reason (not a crash in ``qrhi_texture``)."""
    pytest.importorskip("PySide6")
    fake = _fake_module(monkeypatch, nativegpu.MODULE_VERSION)
    monkeypatch.setattr("PySide6.QtCore.qVersion", lambda: qt)
    with caplog.at_level("WARNING"):
        assert (nativegpu.load() is None) == off
        nativegpu.load()  # asked again: answered from the state, said once
    assert (not off and nativegpu.load() is fake) or (f"Qt {qt} is outside 6.6 to 6.12" in nativegpu.reason())
    assert len([r for r in caplog.records if "native path off" in r.getMessage()]) == (1 if off else 0)


def test_a_whole_island_draw_is_skipped_under_gpu_validation_and_runs_otherwise(monkeypatch):
    """Under ``=gpu`` those children take several times the hang guard's limit: the run says skipped, not crashed."""
    from tests.render.renderfakes import run_child

    monkeypatch.setattr(nativegpu, "debug_mode", lambda: "gpu")
    with pytest.raises(pytest.skip.Exception, match="several times slower"):
        run_child("print('{}')", skip_under_gpu_validation=True)
    monkeypatch.setattr(nativegpu, "debug_mode", lambda: "")
    assert run_child("print('{}')", skip_under_gpu_validation=True) == {}


def test_the_version_the_code_expects_is_the_one_the_module_is_built_with():
    import json

    deps = Path(__file__).resolve().parents[2] / "native" / "d3d12" / "deps.json"
    assert json.loads(deps.read_text(encoding="utf-8"))["version"] == nativegpu.MODULE_VERSION


def test_without_the_module_the_view_keeps_its_own_look(monkeypatch):
    monkeypatch.setattr(nativegpu, "_g_state", {})
    monkeypatch.setenv(nativegpu.ENV, "0")
    assert nativegpu.load() is None and "switched off" in nativegpu.reason()


def test_a_view_that_lets_its_device_go_lets_the_native_hold_on_it_go(monkeypatch):
    """``CRhiView.releaseResources`` detaches NVRHI from a Direct3D 12 device (it would keep the device alive after
    QRhi's goes, with everything released late on it), its pipeline library written first; another backend's
    handles are not read."""
    pytest.importorskip("PySide6")
    from annotoolbox.render import rhiview

    waited = []
    gpu = type("G", (), {"wait_idle": lambda self: waited.append(True), "adapter_id": "1002-73bf-00000000-c1",
                         "pipeline_stats": {"changed": True}, "pipeline_library": lambda self: b"NGPL"})()  # fmt: skip
    monkeypatch.setattr(nativegpu, "_g_state", {"attached": {7: gpu}, "samplers": {(gpu, "linear"): object()}})
    monkeypatch.setattr(nativegpu, "qrhi_handles", lambda rhi: (7, 8))
    released = []
    for backend in ("Vulkan", "D3D12"):
        rhi = type("Rhi", (), {"backendName": lambda self, b=backend: b})()
        ctx = type("Ctx", (), {"m_rhi": rhi, "release": lambda self: released.append(True)})()
        view = SimpleNamespace(m_failed="", _m_device=None, m_ctx=ctx, released=lambda ctx: None)
        rhiview.CRhiView.releaseResources(view)
        assert bool(waited) == (backend == "D3D12") and len(released) == 1 + (backend == "D3D12")
    assert nativegpu._g_state["attached"] == {} and nativegpu._g_state["samplers"] == {}
    assert nativegpu.library_path(gpu).read_bytes() == b"NGPL"  # what the device made, for the next start


def test_the_layer_runs_on_the_software_rasteriser():
    module = native_module()
    gpu = nativegpu.own_device(adapter=-2)
    assert gpu.shader_model >= 0x62 and gpu.binding_tier >= 2
    target = gpu.texture(8, 4, "RGBA8_UNORM", usage="target")
    sampler = gpu.sampler(compare="greater_equal")
    layout = gpu.layout([("texture", 0, 1), ("texture", 3, 1), ("sampler", 11, 1), ("cbuffer", 0, 1)])
    cb = gpu.buffer(256, "constant")
    s = gpu.binding_set(layout, [("texture", 0, target), ("texture", 3, None), ("sampler", 11, sampler),
                                 ("cbuffer", 0, cb)])  # fmt: skip
    assert s is not None
    staging = gpu.staging(8, 4, "RGBA8_UNORM")
    cl = gpu.command_list()
    cl.open()
    cl.write_buffer(cb, bytes(range(16)))
    cl.clear_color(target, 0.0, 1.0, 0.0, 1.0)
    cl.copy_to_staging(staging, target)
    cl.execute()
    px = gpu.read(staging)
    assert len(px) == 8 * 4 * 4 and px[:4] == bytes([0, 255, 0, 255])
    assert gpu.errors == 0, gpu.messages()
    with pytest.raises(RuntimeError, match="unknown format"):
        gpu.texture(4, 4, "NOT_A_FORMAT")
    assert "BC7_UNORM_SRGB" in module.formats()


def test_submits_kept_by_defer_go_to_the_queue_together_in_the_order_they_were_made():
    """``Device.defer_submits``: a list's ``execute`` keeps it and goes on recording into another; the kept ones are
    submitted together when something waits for the GPU (a read-back) or the deferral ends, in the order of the
    executes, however many lists made them."""
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    if not hasattr(gpu, "defer_submits"):
        pytest.skip("a module built before deferred submits")
    target = gpu.texture(8, 4, "RGBA8_UNORM", usage="target")
    shots = [gpu.staging(8, 4, "RGBA8_UNORM") for _ in range(4)]
    first, second = gpu.command_list(), gpu.command_list()
    first.open()
    second.open()
    gpu.defer_submits(True)
    for lst, shot, colour in ((first, 0, (1.0, 0.0, 0.0)), (second, 1, (0.0, 0.0, 1.0)), (first, 2, (0.0, 1.0, 0.0))):
        lst.clear_color(target, *colour, 1.0)
        lst.copy_to_staging(shots[shot], target)
        lst.execute()
    assert [gpu.read(shots[k])[:4] for k in range(3)] == [
        bytes([255, 0, 0, 255]),
        bytes([0, 0, 255, 255]),
        bytes([0, 255, 0, 255]),
    ]
    first.clear_color(target, 1.0, 1.0, 1.0, 1.0)
    first.copy_to_staging(shots[3], target)
    first.execute()
    gpu.defer_submits(False)  # off: kept ones go now
    assert gpu.read(shots[3])[:4] == bytes([255, 255, 255, 255]) and gpu.errors == 0, gpu.messages()
    second.clear_color(target, 0.0, 0.0, 0.0, 1.0)
    second.copy_to_staging(shots[0], target)
    second.execute()  # immediate again
    assert gpu.read(shots[0])[:4] == bytes([0, 0, 0, 255])


def test_a_foreign_list_refuses_a_released_pipeline_and_a_copy_past_a_buffers_end():
    """What the native steps record on QRhi's list raises instead of reading freed or foreign memory: a kept draw
    whose pipeline was let go, a copy past either buffer's end."""
    module = native_module()
    gpu = nativegpu.own_device(adapter=-2)
    if not hasattr(module.CommandList, "native"):
        pytest.skip("a module built before the foreign list's checks")
    small, large = gpu.buffer(256, "structured", stride=16), gpu.buffer(1024, "structured", stride=16)
    cl = gpu.command_list()
    cl.open()
    with pytest.raises(RuntimeError, match="past a buffer's end"):
        module.copy_buffer(cl.native, small.native, 0, large.native, 0, 512)
    with pytest.raises(RuntimeError, match="past a buffer's end"):  # an offset whose sum with the size wraps
        module.copy_buffer(cl.native, small.native, 2**64 - 8, large.native, 0, 16)
    module.copy_buffer(cl.native, large.native, 0, small.native, 0, 256)
    cs = gpu.shader("cs", _compute_dxil(), "main")
    layout = gpu.layout([("rwstructured", 0, 1)])
    pipe = gpu.compute_pipeline(cs, [layout])
    s = gpu.binding_set(layout, [("rwstructured", 0, gpu.buffer(64, "structured,uav", stride=16))])
    vertices = gpu.buffer(64, "vertex")
    item = module.draw_item(pipe, [s], 3, [vertices])
    pipe.release()
    with pytest.raises(RuntimeError, match="released pipeline"):
        module.record_draws(gpu, cl.native, [item], [1], [0], (0.0, 0.0, 4.0, 4.0))
    cl.close()


def _compute_dxil() -> bytes:
    from annotoolbox.infra import dxc

    try:
        compiler = dxc.CDxc.find(os.environ.get("ANNO117_DIR"))
    except dxc.CDxcMissing as exc:
        pytest.skip(f"no shader compiler: {exc}")
    hlsl = "RWStructuredBuffer<float4> o : register(u0); [numthreads(1,1,1)] void main() { o[0] = 1; }"
    done = compiler.compile(hlsl, ["-T", "cs_6_2", "-E", "main"])
    if not done.is_ok:
        pytest.skip(f"the compiler: {done.messages[:200]}")
    return done.object


def test_the_kept_sets_and_buffers_hold_what_they_were_made_with():
    """``CSetCache``: a set per layout and resources, the least used let go past its size; ``CKeptBuffers``: a buffer
    written only when its bytes change, made again when they outgrow it, let go when unused."""
    released, written = [], []

    class FakeRes:
        def __init__(self, size=0):
            self.size = size

        def release(self):
            released.append(self)

    class FakeDev:
        def buffer(self, size, usage, stride=0, name=""):
            return FakeRes(size)

    class FakeLst:
        def write_buffer(self, buf, data, offset=0):
            written.append((buf, data))

    sets = nativegpu.CSetCache(2)
    layout, a, b, c = object(), object(), object(), object()
    first = sets.get(layout, (a,), FakeRes)
    assert sets.get(layout, (a,), FakeRes) is first and len(sets) == 1
    sets.get(layout, (b,), FakeRes)
    sets.get(layout, (a,), FakeRes)  # used again: the newest
    sets.get(layout, (c,), FakeRes)
    assert len(sets) == 2 and released and released[-1] is not first  # (b,) went, (a,) stays
    kept, lst = nativegpu.CKeptBuffers(FakeDev()), FakeLst()
    one = kept.get(lst, "k", bytes(16), frame=1)
    assert one.size == 256 and kept.get(lst, "k", bytes(16), frame=2) is one and len(written) == 1
    two = kept.get(lst, "k", bytes(300), frame=3)
    assert two is not one and two.size == 512 and one in released and len(written) == 2
    assert kept.let_go(before=3) == [] and two not in released
    assert kept.let_go(before=4) == [two] and two in released and not kept.m_held


def test_a_set_kept_with_a_resource_its_owner_let_go_goes_with_it():
    """``CSetCache.let_go``: the sets made with a resource let go (a bridge's wrap unused for some frames, a kept
    buffer) are let go at once. Kept, they were never asked for again (the next wrap has another id) and held their
    sampler descriptors until the device's 2048 were used up and the island view crashed in a binding set."""
    released = []

    class FakeSet:
        def release(self):
            released.append(self)

    sets = nativegpu.CSetCache(512)
    layout, wrap, other = object(), object(), object()
    with_wrap, without = sets.get(layout, (wrap, None), FakeSet), sets.get(layout, (other, None), FakeSet)
    sets.let_go([])
    assert released == [] and len(sets) == 2
    sets.let_go([wrap])
    assert released == [with_wrap] and len(sets) == 1 and sets.get(layout, (other, None), FakeSet) is without
    keys = []
    sets.get(layout, (object(),), FakeSet, keys)
    assert not sets.touch([*keys, (id(layout), id(wrap), id(None))])  # a kept list naming the gone set makes anew


TONEMAP = """
import json, os, sys
import numpy as np
sys.path.insert(0, "scripts")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import native_probe as probe
shipped = probe.shipped_tonemap(os.environ["ANNO117_DIR"])
out = {}
View = probe._view_class()
for mode in ("a", "b"):
    view = View(shipped, mode)
    img = None
    for _ in range(3):
        img = view.picture(160, 90)
    px = np.array([[img.pixelColor(x, y).getRgb()[:3] for x in range(0, 160, 8)] for y in range(0, 90, 6)], float)
    out[mode] = {"std": float(px.std()), "corner": list(px[-1, 0]), "failed": view.m_failed}
print(json.dumps(out))
"""


def test_the_games_shipped_tone_map_draws_on_both_routes_of_step_zero():
    root = os.environ.get("ANNO117_DIR")
    if not root or sys.platform != "win32":
        pytest.skip("needs an installed Anno 117 (ANNO117_DIR) on Windows")
    native_module()
    from tests.render.renderfakes import render_backends, run_child

    if "d3d12" not in render_backends():
        pytest.skip("no Direct3D 12 device")
    got = run_child(TONEMAP)
    for mode in ("a", "b"):
        assert not got[mode]["failed"] and got[mode]["std"] > 30, got  # the tone-mapped gradient, not a clear
    # route A drew into QRhi's target: the same picture as route B's copy through the CPU
    assert all(abs(x - y) < 8 for x, y in zip(got["a"]["corner"], got["b"]["corner"], strict=True)), got


def test_released_resources_and_bad_arguments_raise_instead_of_crashing_the_process():
    """A resource let go and then used, an adapter that does not exist and a framebuffer without targets are errors
    Python can catch, not access violations."""
    module = native_module()
    if not hasattr(module.Buffer, "native"):
        pytest.skip("a module built before the released-resource checks")
    gpu = nativegpu.own_device(adapter=-2)
    buf, tex = gpu.buffer(64, "structured", stride=16), gpu.texture(4, 4, "RGBA8_UNORM", usage="target")
    cl = gpu.command_list()
    cl.open()
    buf.release()
    tex.release()
    with pytest.raises(RuntimeError, match="released"):
        _ = buf.native
    with pytest.raises(RuntimeError, match="released"):
        _ = buf.gpu_address
    with pytest.raises(RuntimeError, match="released"):
        _ = tex.native
    with pytest.raises(RuntimeError, match="released"):
        cl.write_buffer(buf, bytes(4))
    with pytest.raises(RuntimeError, match="released"):
        gpu.framebuffer([tex])
    layout = gpu.layout([("texture", 0, 1), ("structured", 1, 1), ("cbuffer", 0, 1), ("sampler", 0, 1)])
    sampler, cb = gpu.sampler(), gpu.buffer(256, "constant")
    rest = [("cbuffer", 0, cb), ("sampler", 0, sampler)]
    for texture, structured in ((tex, None), (None, buf)):  # NVRHI would write the view through a null handle
        with pytest.raises(RuntimeError, match="released resource"):
            gpu.binding_set(layout, [("texture", 0, texture), ("structured", 1, structured), *rest])
    assert gpu.binding_set(layout, [("texture", 0, None), ("structured", 1, None), *rest]) is not None
    cb.release()
    with pytest.raises(RuntimeError, match="released resource"):
        gpu.binding_set(layout, [("texture", 0, None), ("structured", 1, None), *rest])
    layout.release()
    with pytest.raises(RuntimeError, match="released layout"):
        gpu.binding_set(layout, [])
    with pytest.raises(RuntimeError, match="needs a colour or a depth"):
        gpu.framebuffer([])
    with pytest.raises(RuntimeError, match="unknown address mode"):
        gpu.sampler(address="bogus")
    if hasattr(cl, "clear_color"):
        staging, live = gpu.staging(4, 4, "RGBA8_UNORM"), gpu.texture(4, 4, "RGBA8_UNORM", usage="target")
        for call in (
            lambda: cl.clear_color(tex, 0, 0, 0, 0),
            lambda: cl.clear_depth(tex),
            lambda: cl.write_texture(tex, bytes(64), 16),
            lambda: cl.copy_texture(live, tex),
            lambda: cl.copy_texture(tex, live),
            lambda: cl.copy_to_staging(staging, tex),
            lambda: cl.copy_region(live, 0, 0, 0, 0, tex, 0, 0, 1, 1),
            lambda: cl.clear_uint(buf, 0),
        ):
            with pytest.raises(RuntimeError, match="released"):
                call()
    cl.close()
    with pytest.raises(RuntimeError, match="no adapter"):
        module.Device.create(False, 99)


def test_a_binding_naming_a_resource_of_another_kind_raises_instead_of_crashing_the_process():
    """A buffer in a texture's slot left the texture null, and the view was written through it."""
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    layout = gpu.layout([("texture", 0, 1), ("rwtexture", 1, 1)])
    buf = gpu.buffer(64, "structured", stride=16)
    with pytest.raises(RuntimeError, match="kind texture at slot 0 names no texture"):
        gpu.binding_set(layout, [("texture", 0, buf), ("rwtexture", 1, None)])
    with pytest.raises(RuntimeError, match="kind rwtexture at slot 1 names no texture"):
        gpu.binding_set(layout, [("texture", 0, None), ("rwtexture", 1, buf)])


def test_a_write_whose_offset_wraps_the_sum_past_the_buffer_is_refused_like_one_past_its_end():
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    buf = gpu.buffer(64, "structured", stride=16)
    cl = gpu.command_list()
    cl.open()
    for offset in (61, 2**64 - 4):  # 61 + 8 is past the end; 2**64 - 4 + 8 wraps to 4
        with pytest.raises(RuntimeError, match="past the buffer's end"):
            cl.write_buffer(buf, bytes(8), offset)
    cl.write_buffer(buf, bytes(8), 56)  # the last 8 bytes: allowed
    cl.close()


DEBUG_CHILD = """
import json
from annotoolbox.render import nativegpu
gpu = nativegpu.require().Device.create(True, -2)
out = {"debug": gpu.debug}
if gpu.debug:
    layout = gpu.layout([("texture", 0, 1), ("structured", 1, 1)])
    out["set"] = gpu.binding_set(layout, [("texture", 0, None), ("structured", 1, None)]) is not None
    out["errors_set"] = gpu.errors
    tex = gpu.texture(4, 4, "RGBA8_UNORM", usage="target")
    cl = gpu.command_list()
    cl.open()
    cl.clear_color(tex, 0.5, 0.5, 0.5, 1.0)
    cl.execute()
    gpu.wait_idle()
    out["errors_warning"] = gpu.errors
    cl.transitions([(tex.native, 0x4, 0xC0)])
    cl.execute()
    gpu.wait_idle()
    out["errors_error"] = gpu.errors
    out["lines"] = gpu.messages()
    out["errors_read"] = gpu.errors
print(json.dumps(out))
"""


def test_the_debug_layer_takes_a_set_that_leaves_a_slot_out_and_names_its_messages_by_severity_and_id():
    """In a child: the layer must be on before the process's first device. NVRHI's validation layer (on with it) asks
    every slot of a layout, so the module's null views are made beneath it; a warning is not an error, an error is
    one and stays counted after ``messages`` read it."""
    native_module()
    from tests.render.renderfakes import run_child

    got = run_child(DEBUG_CHILD)
    if not got["debug"]:
        pytest.skip("no debug layer (Windows' Graphics Tools)")
    assert got["set"] and got["errors_set"] == 0 and got["errors_warning"] == 0  # a plain device's way
    assert got["errors_error"] == 1 and got["errors_read"] == 1  # a transition from a state the texture is not in
    assert any(line.startswith("d3d12 warning #") for line in got["lines"])
    assert any(line.startswith("d3d12 error #") and "Before state" in line for line in got["lines"])


def test_a_recording_carries_the_states_moves_resources_for_each_step_and_gives_them_back():
    """``Recording``: a resource is found in its home (QRhi's state, or a shader read), moved when a step asks another,
    a step that writes what an earlier one wrote waits for it, and everything goes back in its home."""
    module = native_module()
    if not hasattr(module, "Recording"):
        pytest.skip("a module built before the recording")
    gpu = nativegpu.own_device(adapter=-2)
    rec = module.Recording(gpu, 1)  # no list is recorded into: ``plan`` and ``unwind`` only say what would be
    read, write, target = 0xC0, 0x8, 0x4
    rec.home(1, target)  # QRhi's render target
    rec.home(1, 0x1)  # the first state said stands
    assert rec.plan([(1, read), (2, write)]) == ([(1, target, read), (2, read, write)], False)
    items, barrier = rec.plan([(2, write), (3, write)])  # writes what the last one wrote
    assert (items, barrier) == ([(3, read, write)], True)
    assert rec.plan([(2, read)]) == ([(2, write, read)], False)
    items, barrier = rec.unwind()
    assert sorted(items) == [(1, read, target), (3, write, read)] and not barrier
    assert rec.unwind() == ([], False)  # given back: nothing more to give


def test_a_recording_that_wrote_in_place_ends_with_a_barrier_and_a_copy_moves_into_the_copy_states():
    module = native_module()
    if not hasattr(module, "Recording"):
        pytest.skip("a module built before the recording")
    gpu = nativegpu.own_device(adapter=-2)
    rec = module.Recording(gpu, 1)
    read, write, copy_dest, copy_source = 0xC0, 0x8, 0x400, 0x800
    rec.home(6, write)  # an unordered resource QRhi tracks as such: the step finds it so
    assert rec.plan([(6, write)]) == ([], False)
    assert rec.unwind() == ([], True)  # written, never moved: the work after it waits
    rec = module.Recording(gpu, 1)
    rec.plan([(6, write)])
    assert rec.plan([(5, copy_dest), (6, copy_source)]) == ([(5, read, copy_dest), (6, write, copy_source)], False)
    items, _barrier = rec.unwind()
    assert sorted(items) == [(5, copy_dest, read), (6, copy_source, read)]


def test_a_binding_set_the_full_sampler_heap_cannot_hold_raises_and_one_fits_again_once_sets_are_let_go():
    """The shader-visible sampler heap holds 2048 descriptors at most: a set past them is refused (NVRHI wrote its
    samplers through an invalid index and the driver crashed the island view), and the descriptors of sets let go
    come back after the frames that may still read them."""
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    sampler = gpu.sampler()
    layout = gpu.layout([("sampler", slot, 1) for slot in range(16)])
    items = [("sampler", slot, sampler) for slot in range(16)]
    made = []
    with pytest.raises(RuntimeError, match="sampler descriptor heap is full"):
        for _ in range(2048 // 16 + 1):
            made.append(gpu.binding_set(layout, items))
    assert 0 < len(made) <= 2048 // 16
    for kept in made:
        kept.release()
    for _ in range(gpu.keep_frames + 1):
        gpu.end_frame()
    assert gpu.binding_set(layout, items) is not None


class FakePoolDevice:
    """A device of ``CBufferPool``: its buffers by number, the frames ``end_frame`` counted."""

    keep_frames = 3

    def __init__(self) -> None:
        self.frame, self.made, self.released = 0, [], []

    def buffer(self, size, usage, stride=0, name=""):
        made = SimpleNamespace(size=size, usage=usage, release=lambda: self.released.append(made))
        self.made.append(made)
        return made


class FakeWrites:
    def __init__(self) -> None:
        self.writes = []

    def write_buffer(self, buffer, data, offset=0):
        self.writes.append((buffer, len(data), offset))


def test_a_pool_places_pieces_in_one_buffer_and_reuses_a_freed_one_after_the_frames_in_flight():
    """``CBufferPool``: pieces 256-byte aligned in one block, a freed piece reused only once the frames that may still
    read it are done, joined to its free neighbours; a piece over a quarter of a block gets a buffer of its own,
    let go late."""
    device, writes = FakePoolDevice(), FakeWrites()
    pool = nativegpu.CBufferPool(device, "vertex,index", "meshes", block_bytes=4096)
    a, b, c = (pool.place(writes, bytes(size)) for size in (100, 300, 16))
    assert len(device.made) == 1 and [a.offset, b.offset, c.offset] == [0, 256, 768]
    assert writes.writes == [(device.made[0], 100, 0), (device.made[0], 300, 256), (device.made[0], 16, 768)]
    pool.free(a)
    pool.free(b)
    assert pool.place(writes, bytes(16)).offset == 1024  # freed this frame: a frame in flight may read them
    device.frame = 4
    reused = pool.place(writes, bytes(500))
    assert reused.offset == 0 and reused.buffer is device.made[0]  # both freed pieces joined into one range
    large = pool.place(writes, bytes(2000))
    assert large.offset == 0 and large.buffer is device.made[1] and large.block < 0
    pool.free(large)
    assert device.released == [device.made[1]]
    for _ in range(4):
        pool.place(writes, bytes(1024))  # the block is full: a second one
    assert len(device.made) == 3
    pool.release()
    assert device.made[0] in device.released and device.made[2] in device.released


def test_a_piece_given_back_after_its_pool_was_released_is_not_handed_out_again():
    """An owner that lets its pieces go after the pool's own release (the distance clusters after their objects):
    their ranges named blocks that are gone, and a block made since would have handed them out a second time."""
    device, writes = FakePoolDevice(), FakeWrites()
    pool = nativegpu.CBufferPool(device, "vertex,index", "meshes", block_bytes=4096)
    old, large = pool.place(writes, bytes(256)), pool.place(writes, bytes(2000))
    pool.release()
    kept = pool.place(writes, bytes(256))  # a block made after the release: its first range
    pool.free(old)
    pool.free(large)  # its buffer released with the pool: not a second time
    device.frame = 10
    assert pool.place(writes, bytes(256)).offset != kept.offset
    assert device.released.count(device.made[1]) == 1


def test_a_pooled_constant_piece_is_bound_by_its_offset_and_size():
    """``binding_set`` hands the module a pool's piece of a constant buffer as its buffer with its offset and size."""
    piece = nativegpu.SPlaced("buffer", 512, 0, 256)
    spec = nativelayout.SLayoutSpec(2, [nativelayout.SItem("cbuffer", 0, 1, "cbTerrainNode")])
    got = []
    device = SimpleNamespace(binding_set=lambda layout, items: got.append(items))
    nativegpu.binding_set(device, "layout", spec, {"cbTerrainNode": piece}, {})
    assert got == [[("cbuffer", 0, "buffer", {"offset": 512, "range": 256})]]


class FakeLibraryDevice:
    """A device's pipeline library as the module keeps it: its bytes, what was opened, whether it changed."""

    adapter_id = "10de-2702-00000000-a1"

    def __init__(self, changed: bool = True, pending: int = 0) -> None:
        self.opened, self.changed, self.pending = [], changed, pending

    @property
    def pipeline_stats(self):
        return {"changed": self.changed, "pending": self.pending}

    def pipeline_library(self):
        self.changed = False
        return b"NGPL library"

    def mark_pipelines_changed(self):
        self.changed = True

    def open_pipeline_library(self, data):
        self.opened.append(data)
        return True


def test_the_pipeline_library_is_kept_per_adapter_and_written_once_the_workers_rest(monkeypatch):
    """The library's file is one per adapter in the cache; it is written only when pipelines were stored since and no
    worker has been busy, at most every ``SAVE_AFTER_S``; a later device opens it from there."""
    monkeypatch.setattr(nativegpu, "_g_state", {})
    device = FakeLibraryDevice()
    assert not nativegpu.open_pipelines(device)  # none yet
    assert nativegpu.library_path(device).parent.name == nativegpu.PIPELINES_DIR
    busy = FakeLibraryDevice(pending=2)
    nativegpu.keep_pipelines(busy, 100.0)
    assert busy.changed and not nativegpu.library_path(busy).exists()  # its workers still make pipelines
    nativegpu.keep_pipelines(device, 100.0)
    for thread in threading.enumerate():
        if thread.name == "pipeline-library":
            thread.join(10)
    assert nativegpu.library_path(device).read_bytes() == b"NGPL library" and not device.changed
    device.changed = True
    nativegpu.keep_pipelines(device, 100.0 + nativegpu.SAVE_AFTER_S / 2)
    assert device.changed  # not again so soon
    later = FakeLibraryDevice(changed=False)
    assert nativegpu.open_pipelines(later) and later.opened == [b"NGPL library"]
    assert not nativegpu.save_pipelines(later)  # nothing stored since: the file stays as it is


def test_a_devices_adapter_id_is_asked_of_the_module_once(monkeypatch):
    """Each ask of ``adapter_id`` goes through DXGI: ``keep_pipelines``, called twice a frame, asks once per device."""
    monkeypatch.setattr(nativegpu, "_g_state", {})
    asked = []

    class Counted(FakeLibraryDevice):
        @property
        def adapter_id(self):
            asked.append(1)
            return "10de-2702-00000000-a1"

    device, other = Counted(changed=False), Counted(changed=False)
    for step in range(3):
        nativegpu.keep_pipelines(device, 100.0 + step)
        nativegpu.library_path(device)
    assert len(asked) == 1
    nativegpu.library_path(other)  # another device is asked for itself
    assert len(asked) == 2


def test_a_pipeline_made_in_the_background_is_drawn_once_in_and_a_later_start_loads_it_from_the_library():
    """A pipeline asked for in the background is ready once a worker made it and is stored in the device's library;
    the library's bytes open on a new device (not those of another file format or driver: it starts empty), whose
    same pipeline is then loaded, not made."""
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    cs = gpu.shader("cs", _compute_dxil(), "main")
    layout = gpu.layout([("rwstructured", 0, 1)])
    pipe = gpu.compute_pipeline(cs, [layout], background=True)
    for _ in range(5000):
        if pipe.ready or pipe.error:
            break
        time.sleep(0.002)
    assert pipe.ready and not pipe.error
    stats = gpu.pipeline_stats
    assert stats["made"] == 1 and stats["stored"] == 1 and stats["changed"] and not stats["pending"]
    data = gpu.pipeline_library()
    assert data[:4] == b"NGPL" and not gpu.pipeline_stats["changed"]
    again = nativegpu.own_device(adapter=-2)
    assert not again.open_pipeline_library(data[:4] + b"\x02" + data[5:])  # another format of the file
    assert not again.open_pipeline_library(data.replace(gpu.driver_version.encode(), b"0.0.0.0"))  # another driver
    assert again.open_pipeline_library(data) and not again.open_pipeline_library(data)  # once, before any pipeline
    made = again.compute_pipeline(again.shader("cs", _compute_dxil(), "main"), [again.layout([("rwstructured", 0, 1)])])
    stats = again.pipeline_stats
    assert made.ready and stats["loaded"] == 1 and stats["made"] == 0 and stats["opened"]


def test_the_samplers_and_adapter_id_kept_for_a_device_go_with_it_and_a_views_stay(monkeypatch):
    """Each cached sampler holds its device alive: a device of our own is let go with ``forget_device``, and
    ``forget_unattached`` keeps what a view's attached device made."""
    view, own, other = object(), object(), object()
    monkeypatch.setattr(
        nativegpu,
        "_g_state",
        {
            "attached": {7: view},
            "samplers": {(view, "linear"): 1, (own, "linear"): 2, (own, "point"): 3, (other, "linear"): 4},
            "adapter_ids": {view: "a", own: "b", other: "c"},
        },
    )
    nativegpu.forget_device(other)
    assert sorted(key[1] for key in nativegpu._g_state["samplers"] if key[0] is own) == ["linear", "point"]
    assert other not in nativegpu._g_state["adapter_ids"] and len(nativegpu._g_state["samplers"]) == 3
    nativegpu.forget_unattached()
    assert list(nativegpu._g_state["samplers"]) == [(view, "linear")]
    assert nativegpu._g_state["adapter_ids"] == {view: "a"}


def test_a_device_of_our_own_is_not_kept_by_the_sampler_cache_once_it_is_forgotten(monkeypatch):
    native_module()
    monkeypatch.setattr(nativegpu, "_g_state", {})
    gpu = nativegpu.own_device(adapter=-2)
    plan = SimpleNamespace(samplers={(0, 11): "cLinearClampCmpSampler"})
    assert nativegpu.samplers(gpu, plan)[(0, 11)] is nativegpu.samplers(gpu, plan)[(0, 11)]
    assert len(nativegpu._g_state["samplers"]) == 1
    nativegpu.forget_unattached()
    assert nativegpu._g_state["samplers"] == {}


def test_older_library_bytes_that_arrive_late_do_not_replace_newer_ones(monkeypatch, tmp_path):
    """A write on a thread of its own can finish after a newer synchronous one: the file keeps the newer bytes."""
    monkeypatch.setattr(nativegpu, "_g_state", {})
    path, first_waits, release_first = tmp_path / "lib.bin", threading.Event(), threading.Event()
    real_lock = nativegpu._WRITE_LOCK

    class GatedLock:
        """The older thread stops before the lock, so the newer one writes first and the older then arrives late."""

        def __enter__(self):
            if threading.current_thread().name == "older":
                first_waits.set()
                release_first.wait(10)
            return real_lock.__enter__()

        def __exit__(self, *exc):
            return real_lock.__exit__(*exc)

    monkeypatch.setattr(nativegpu, "_WRITE_LOCK", GatedLock())
    device = FakeLibraryDevice()
    older = threading.Thread(target=nativegpu._write_library, args=(device, path, b"old", 1), name="older")
    older.start()
    assert first_waits.wait(10)
    nativegpu._write_library(device, path, b"new", 2)
    assert path.read_bytes() == b"new"
    release_first.set()
    older.join(10)
    assert not older.is_alive()
    assert path.read_bytes() == b"new"
    assert nativegpu._write_library(device, path, b"old", 1) and path.read_bytes() == b"new"  # dropped, no error


def test_a_failed_library_write_marks_the_library_changed_again(monkeypatch, tmp_path):
    monkeypatch.setattr(nativegpu, "_g_state", {})
    device = FakeLibraryDevice(changed=False)
    monkeypatch.setattr(nativegpu.buildcache, "write_atomic", lambda *_args: (_ for _ in ()).throw(OSError(28, "full")))
    assert not nativegpu._write_library(device, tmp_path / "lib.bin", b"x", 1)
    assert device.changed
    assert nativegpu._g_state.get("written", {}) == {}  # the failed bytes are no newer than a later write


def test_a_view_heap_that_grows_while_sets_are_made_keeps_the_old_heap_until_its_frames_are_done():
    """NVRHI replaces a full shader-visible heap at once and frees the old one: the module holds it for
    ``keep_frames`` more frames, and the layer (with ``ANNO_D3D12_DEBUG``) has no error."""
    native_module()
    gpu = nativegpu.own_device(adapter=-2, view_heap_size=64)
    layout = gpu.layout([("texture", slot, 1) for slot in range(16)])
    items = [("texture", slot, None) for slot in range(16)]
    sets = [gpu.binding_set(layout, items) for _ in range(12)]
    assert gpu.heap_growths >= 1 and len(sets) == 12
    gpu.wait_idle()
    for _ in range(gpu.keep_frames + 1):
        gpu.end_frame()
    assert gpu.errors == 0, gpu.messages()


def test_a_heap_a_clear_replaces_while_a_list_is_in_flight_is_held_until_its_frames_are_done():
    """A clear of a UAV texture allocates a view with no watch around it; the device's own reference to the heap
    still keeps the replaced one, and a list submitted before the growth is in flight when it happens."""
    native_module()
    gpu = nativegpu.own_device(adapter=-2, view_heap_size=64)
    if not hasattr(gpu, "late_heaps"):
        pytest.skip("a module built before the held heaps")
    cl = gpu.command_list()
    cl.open()
    first = gpu.texture(4, 4, "RGBA8_UNORM", usage="uav")
    cl.clear_color(first, 1, 0, 0, 1)
    cl.execute()  # not waited for
    textures = [first]
    for _ in range(200):
        textures.append(gpu.texture(4, 4, "RGBA8_UNORM", usage="uav"))
        cl.clear_color(textures[-1], 0, 1, 0, 1)
        cl.execute()  # a list a clear: a heap that grows inside one list is a list the layer refuses (NVRHI's limit)
    gpu.end_frame()
    assert gpu.late_heaps >= 1, "the replaced heap was dropped at once"
    cl.execute()
    cl.close()
    gpu.wait_idle()
    for _ in range(gpu.keep_frames + 1):
        gpu.end_frame()
    assert gpu.late_heaps == 0
    # NVRHI's clear takes its UAV descriptor after it set the list's heap: the clear that grows the heap is refused by
    # the layer (one more reason for a big heap); a heap freed under a list in flight would be another error
    assert all("ClearUnorderedAccessView" in line for line in gpu.messages() if "error" in line), gpu.messages()


def _short_write_device():
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    cl = gpu.command_list()
    cl.open()
    return gpu, cl


def test_a_texture_write_whose_bytes_are_fewer_than_the_level_needs_is_refused_before_it_reads_past_them():
    """NVRHI copies the level's rows from the caller's bytes and checks none of it: a cut-short file read past them."""
    gpu, cl = _short_write_device()
    tex = gpu.texture(8, 8, "RGBA8_UNORM", mips=2)
    cl.write_texture(tex, bytes(8 * 8 * 4), 32)  # level 0, exact
    cl.write_texture(tex, bytes(4 * 4 * 4), 16, 0, 1)  # level 1
    with pytest.raises(RuntimeError, match="holds 255 bytes, the level needs 256"):
        cl.write_texture(tex, bytes(255), 32)
    with pytest.raises(RuntimeError, match="holds 0 bytes"):
        cl.write_texture(tex, b"", 32)
    with pytest.raises(RuntimeError, match="the level needs more than 2"):  # a pitch whose product wraps
        cl.write_texture(tex, bytes(256), 2**62)
    with pytest.raises(RuntimeError, match="not in the texture"):
        cl.write_texture(tex, bytes(4096), 32, 0, 2)
    with pytest.raises(RuntimeError, match="not in the texture"):
        cl.write_texture(tex, bytes(4096), 32, 1, 0)
    block = gpu.texture(8, 8, "BC1_UNORM")  # 2 x 2 blocks of 8 bytes: two rows of 16
    cl.write_texture(block, bytes(32), 0)
    with pytest.raises(RuntimeError, match="needs 32"):
        cl.write_texture(block, bytes(31), 0)
    cl.close()


def test_a_copy_outside_a_texture_and_a_constant_view_past_its_buffer_are_refused():
    gpu, cl = _short_write_device()
    small, large = gpu.texture(4, 4, "RGBA8_UNORM", mips=3), gpu.texture(8, 8, "RGBA8_UNORM", mips=3)
    cl.copy_region(large, 0, 0, 4, 4, small, 0, 0, 4, 4)
    for args in (
        (large, 0, 0, 5, 4, small, 0, 0, 4, 4),
        (large, 0, 3, 0, 0, small, 0, 0, 1, 1),
        (large, 1, 0, 0, 0, small, 0, 0, 1, 1),
        (small, 0, 0, 0, 0, large, 0, 0, 8, 8),
        (large, 0, 0, 2**32 - 1, 0, small, 0, 0, 4, 4),
    ):
        with pytest.raises(RuntimeError, match="outside a texture"):
            cl.copy_region(*args)
    layout = gpu.layout([("cbuffer", 0, 1)])
    cb = gpu.buffer(512, "constant")
    gpu.binding_set(layout, [("cbuffer", 0, cb, {"offset": 256, "range": 256})])
    for offset, size in ((256, 257), (513, 1), (2**64 - 16, 256)):
        with pytest.raises(RuntimeError, match="past the buffer's end"):
            gpu.binding_set(layout, [("cbuffer", 0, cb, {"offset": offset, "range": size})])
    with pytest.raises(RuntimeError, match="descriptors or bytes"):
        gpu.layout([("push", 0, 70000)])
    cl.close()


def test_the_sets_of_a_kept_draw_are_released_late_with_the_draw():
    """A set the draw holds goes through the late releases when the draw goes, as the set's own release does: a list
    of QRhi's that recorded the draw may still read it for the frames in flight."""
    module = native_module()
    gpu = nativegpu.own_device(adapter=-2)
    if not hasattr(gpu, "late_resources"):
        pytest.skip("a module built before the late release of a draw's sets")
    cs = gpu.shader("cs", _compute_dxil(), "main")
    layout = gpu.layout([("rwstructured", 0, 1)])
    pipe = gpu.compute_pipeline(cs, [layout])
    s = gpu.binding_set(layout, [("rwstructured", 0, gpu.buffer(64, "structured,uav", stride=16))])
    item = module.draw_item(pipe, [s], 3, [gpu.buffer(64, "vertex")])
    s.release()  # the set's own handle: late, three frames
    for _ in range(gpu.keep_frames + 1):
        gpu.end_frame()
    assert gpu.late_resources == 0
    del item  # the draw's reference to the set: late as well, not freed at once
    assert gpu.late_resources >= 1
    for _ in range(gpu.keep_frames + 1):
        gpu.end_frame()
    assert gpu.late_resources == 0


def test_two_threads_asking_for_their_first_pipeline_together_both_get_one():
    native_module()
    gpu = nativegpu.own_device(adapter=-2)
    cs = gpu.shader("cs", _compute_dxil(), "main")
    layout = gpu.layout([("rwstructured", 0, 1)])
    got, gate = [], threading.Barrier(4)

    def ask(background):
        gate.wait()
        got.append(gpu.compute_pipeline(cs, [layout], background=background))

    threads = [threading.Thread(target=ask, args=(i % 2 == 0,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert len(got) == 4
    for _ in range(5000):
        if all(p.ready or p.error for p in got):
            break
        time.sleep(0.002)
    assert all(p.ready and not p.error for p in got)
