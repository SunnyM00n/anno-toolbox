"""Step 5 on the native backend (render/shadingnative, nativeforeign, skynative, atmospherenative): the states a
stretch of work on QRhi's list carries and gives back, the barriers between its writes, the upsample's blend states
from the technique, what the transparent pass reads of the clouds; with the game and the module: every shader of
the step bound into a pipeline on Windows' software rasteriser, and an island lit natively in the island view."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from tests.render.renderfakes import native_modules

from annotoolbox.render import atmospherenative, nativeforeign, shadingnative
from annotoolbox.render.gamelight import SSky


class FakeResource:
    def __init__(self, native: int) -> None:
        self.native = native


class FakeNative:
    """The module's ``Recording``: what Python told it, in order (its states are tested in test_nativegpu)."""

    def __init__(self) -> None:
        self.calls: list = []

    def __getattr__(self, name: str):
        return lambda *args: self.calls.append((name, *args))


def _recording() -> nativeforeign.CRecording:
    rec = object.__new__(nativeforeign.CRecording)
    rec.m_native, rec.m_bridge = FakeNative(), SimpleNamespace(m_reads={7: 0x4})
    return rec


def test_a_stretch_on_qrhis_list_hands_the_module_its_homes_steps_and_copies_and_gives_back():
    rec = _recording()
    rec.m_bridge.texture = lambda _texture: ("wrapped", 7)
    assert rec.qrhi(object()) == "wrapped"  # found in the state the bridge read from QRhi
    rec.dispatch("step", [3, 2, 1])
    rec.copy_buffer(FakeResource(5), FakeResource(6), 64)
    rec.copy_texture(FakeResource(8), FakeResource(9))
    rec.finish()
    assert rec.m_native.calls == [("home", 7, 0x4), ("dispatch", "step", (3, 2, 1)), ("copy_buffer", 5, 6, 64),
                                  ("copy_texture", 8, 9), ("finish",)]  # fmt: skip
    assert rec.m_bridge.m_reads == {}


def test_a_stretch_that_raises_still_gives_every_resource_back():
    """QRhi records the rest of its frame from the states it tracks: a stretch cut short by a raise moves back what
    it moved before the raise (``with Recording``)."""
    rec = _recording()
    with pytest.raises(RuntimeError), rec:
        rec.dispatch("step", (1, 1, 1))
        raise RuntimeError("a dispatch that did not bind")
    assert rec.m_native.calls[-1] == ("finish",) and rec.m_bridge.m_reads == {}


def test_the_upsample_blends_as_its_technique_says():
    state = {"cullmode": "NONE", "alphablendenable": "TRUE", "independentblendenable": "TRUE",
             "srcblend[0]": "ONE", "dstblend[0]": "SRC_ALPHA", "srcblendalpha[0]": "ZERO",
             "dstblendalpha[0]": "ONE", "srcblend[1]": "ZERO", "dstblend[1]": "ONE", "colorwriteenable[0]": "0x7",
             "colorwriteenable[1]": "0x0"}  # fmt: skip
    first, second = atmospherenative.blends(state, 2)
    assert first == (True, "one", "src_alpha", "add", "zero", "one", "add", 7)
    assert second == (True, "zero", "one", "add", "zero", "one", "add", 0)
    assert atmospherenative.blends({}, 1) == [(False, "one", "zero", "add", "one", "zero", "add", 15)]


class FakeHistoryOwner:
    """What the scattering's history reads of the native shading: the camera record, the device, the module's list."""

    def __init__(self) -> None:
        from annotoolbox.infra.dxc import SConstantBuffer, SVariable

        members = [
            SVariable("MtxViewPrev", 0, 64, "float4x4", 4, 4),
            SVariable("MtxProjPrev", 64, 64, "float4x4", 4, 4),
        ]
        self.m_element = SConstantBuffer("cCameraBuffer", 128, [SVariable("$Element", 0, 128, "CameraData",
                                                                          members=members)])  # fmt: skip
        self.written: list[bytes] = []
        self.m_device = SimpleNamespace(buffer=lambda *_args, **_kwargs: "cameras")
        self.m_common = SimpleNamespace(m_list=SimpleNamespace(write_buffer=lambda _b, data: self.written.append(data)))


def test_the_clouds_and_fog_history_reprojects_from_last_frames_camera_and_settles_in_four_still_frames():
    import numpy as np

    from annotoolbox.render import gameshader as gs

    owner = FakeHistoryOwner()
    history = atmospherenative.CScatteringHistory(owner)
    turned = np.identity(4)
    turned[3, 0] = 5.0
    first = gs.SCamera(np.zeros(3), np.identity(4), np.identity(4), 0.1, 100.0, (8, 8))
    second = gs.SCamera(np.zeros(3), turned, np.identity(4), 0.1, 100.0, (8, 8))
    left = []
    for camera in (first, second, second, second, second, second, second):
        history.step(camera, (4, 4))
        left.append(history.m_settle_left)
    assert left == [4, 4, 3, 2, 1, 0, 0]  # a moved camera starts the count again
    assert history.m_frame_counter == 7  # cFrameCounter turns the marched pixel of each quad
    prev_view = np.frombuffer(owner.written[1][:64], "<f4").reshape(4, 4)
    assert np.allclose(prev_view, np.identity(4))  # the second frame reprojects from the first one's view
    assert history.m_has_stepped
    history.forget()
    assert history.m_settle_left == 0


def test_the_kept_cloud_cache_scrolls_with_the_camera_and_is_made_anew_for_a_new_sun_or_a_jump_in_time():
    import numpy as np

    from annotoolbox.render import skynative

    shifted = []
    sky = object.__new__(skynative.CNativeSky)
    sky.m_kernels = {"shift": SimpleNamespace(dispatch=lambda _list, _named, fill, grid: shifted.append(grid))}
    sky.m_list = SimpleNamespace(uav_barrier=lambda: None)
    sky.m_description = SimpleNamespace(m_is_cache_kept=True, m_seconds=1.0, m_wind="calm")
    sky._m_cache_at = None
    sky._named = lambda _key, named: named
    camera, sun = SimpleNamespace(eye=np.array([1.0, 2.0, 3.0])), SSky((0.0, 1.0, 0.0), (), (), is_night=False)
    assert sky._shift(camera, sun, {}) == 1.0  # nothing kept yet
    assert sky._shift(camera, sun, {}) == skynative.CACHE_BLEND and shifted == [(16, 16, 16)]
    assert sky._shift(camera, SSky((1.0, 0.0, 0.0), (), (), is_night=False), {}) == 1.0  # a new sun
    sky.m_description.m_seconds = 9.0
    assert sky._shift(camera, SSky((1.0, 0.0, 0.0), (), (), is_night=False), {}) == 1.0  # the clock jumped
    sky.m_description.m_is_cache_kept = False
    assert sky._shift(camera, SSky((1.0, 0.0, 0.0), (), (), is_night=False), {}) == 1.0  # the switch is off
    assert len(shifted) == 1


def test_the_skys_chain_runs_over_frames_in_steps_and_a_new_one_waits_for_the_last(monkeypatch):
    """The whole chain ran in one frame, up to a second on the window's thread (performance.md 6, item 2): a frame
    runs its steps for about ``STEP_BUDGET_S``, the rest in the next frames, and a new chain begins after it."""
    from annotoolbox.render import skynative

    made, ran = [], []

    def steps(sky, clouds, clouds_only):
        made.append(sky)
        for k in range(4):
            ran.append((sky, k))
            yield

    clock = iter(range(100))
    ticks = SimpleNamespace(perf_counter=lambda: next(clock) * skynative.STEP_BUDGET_S / 3)
    monkeypatch.setattr(skynative, "time", ticks)
    sky = object.__new__(skynative.CNativeSky)
    sky.m_description, sky.m_clouds, sky._m_done, sky._m_steps = None, {}, (), None
    sky.m_handover, sky.m_list, sky.m_qrhi_cube = SimpleNamespace(take_back=lambda *_: None), None, None
    sky._steps = steps
    first, second = (
        SSky((0.0, 1.0, 0.0), (), (), is_night=False),
        SSky((1.0, 0.0, 0.0), (), (), is_night=False),
    )
    assert sky._sky(first) and ran == [(first, 0), (first, 1)]  # two steps fit the budget
    assert sky._sky(second) and made == [first] and len(ran) == 4  # the first chain goes on
    assert sky._sky(second) and sky._m_steps is None and len(ran) == 4  # its end
    assert sky._sky(second) and made == [first, second]
    assert sky._sky(second) and sky._sky(second) and not sky._sky(second)  # done: nothing new to run


def test_the_transparent_pass_reads_the_clouds_shadow_only_once_it_was_made():
    seen = shadingnative.SCloudsSeen(None, {"cTransmittanceMap": 1, "cCloudBaseNoise": 2})
    assert seen.inputs() == {"cCloudBaseNoise": 2}
    seen.is_shadowed = True
    assert seen.inputs() == {"cTransmittanceMap": 1, "cCloudBaseNoise": 2}


@pytest.mark.xdist_group("island_view")
def test_every_shader_of_the_step_binds_on_the_software_rasteriser():
    from tests.render.renderfakes import native_module

    natives = native_modules()
    native_module()
    from annotoolbox.render import nativegpu

    gpu = nativegpu.own_device(adapter=-2)
    found = shadingnative.shaders(natives)
    assert {"atm.select", "atm.accumulate", "sky.shift"} <= set(found)  # the shipped variant accumulates over frames
    common = shadingnative.CCommon(gpu, natives)
    draws = ("atm.quad", "atm.down", "atm.up")
    kernels = [common.kernel(s) for key, s in found.items() if key not in draws and not key.startswith("sky.")]
    refl = natives.reflection
    quad = (found["atm.quad"], refl(found["atm.quad"]))
    down = nativeforeign.CForeignKernel.draw(gpu, {"vs": quad, "ps": (found["atm.down"], refl(found["atm.down"]))},
                                            atmospherenative.DOWN_STATE, common.m_stand_ins)  # fmt: skip
    shading = kernels[0]
    resolved = shading.resolve({})  # every binding stood in: zeros, white for the clear-air maps
    assert set(resolved) >= {"cGBuffer0", "cDepth", "cDstColor", "cLightBuffer", "cShadowInformation"}
    assert resolved["cSSSTex"] is common.m_stand_ins.white_texture()
    sets = shading.sets(0, resolved, shading.write(common.m_list, 0, None))
    assert len(sets) == len(shading.m_layouts)
    common.m_list.execute()
    for k in [*kernels, down]:
        k.release()
    common.release()
    assert gpu.errors == 0, gpu.messages()


DRAW = """
import json, sys
sys.path.insert(0, "scripts")
import native_compare as nc
from annotoolbox.editor import editorapp
from annotoolbox.islandkit.editsession import CEditSession
app = editorapp.CApp()
app.open("anno117", nc.island_path(app.files(), "roman_island_small_01"))
session = CEditSession(json.loads(app.m_editor.island_json()), app.m_editor.edits())
session.finish_loading()
cams = nc.cameras(session)
cams.pop("whole")
pictures, numbers = nc.one_way(session, app.m_editor, cams, (320, 180), 1, 600.0, "shading")
print(json.dumps({"nodes": numbers["nodes"], "said": numbers["said"], "failed": numbers["failed"]}))
"""


def test_an_island_is_lit_natively_in_the_island_view():
    native_modules()
    from tests.render.renderfakes import native_module, render_backends, run_child

    native_module()
    if "d3d12" not in render_backends():
        pytest.skip("no Direct3D 12 device")
    got = run_child(DRAW, skip_under_gpu_validation=True)
    assert not got["failed"] and not got["said"], got
    assert got["nodes"]["close"]["shading_native"] == 1, got


def test_the_clouds_shadow_is_kept_while_its_inputs_and_the_scene_stand():
    import numpy as np

    from annotoolbox.render import gameshader

    native = object.__new__(shadingnative.CNativeShading)
    native._m_shadow_made = None
    native.m_sky = SimpleNamespace(m_clouds={"cSelfShadowCacheRO": object()})
    clouds = SimpleNamespace(moment=lambda: ("ambient", 1.0, (0.0, 0.0)), maps_ready=lambda: True)
    cascades = SimpleNamespace(used=3, size=2048, max_distance_m=500.0, is_gpu=True)
    sky = SimpleNamespace(sun=(0.0, 1.0, 0.0), is_night=False)

    def camera(x: float):
        return gameshader.SCamera(np.array([x, 0.0, 0.0]), np.identity(4), np.identity(4), 0.1, 10.0, (4, 4))

    def kept(scene, cam=0.0, moment=("ambient", 1.0, (0.0, 0.0))) -> bool:
        clouds.moment = lambda: moment
        return native._is_shadow_kept(camera(cam), sky, clouds, cascades, scene)

    assert not kept(("a",))  # the first frame makes it
    assert kept(("a",)) and kept(("a",))
    assert not kept(("b",)) and kept(("b",))  # the scene changed
    assert not kept(("b",), cam=1.0) and kept(("b",), cam=1.0)  # the camera
    assert not kept(("b",), cam=1.0, moment=("ambient", 2.0, (0.0, 0.0)))  # the clouds' clock
    native.m_sky.m_clouds = {"cSelfShadowCacheRO": object()}  # the map made anew
    assert not kept(("b",), cam=1.0, moment=("ambient", 2.0, (0.0, 0.0)))
