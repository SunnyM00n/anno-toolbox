"""The water and the transparent pass on the native backend (render/waternative): a technique's vertex shader picked
by the bindings it shares with the pixel shader, the pass's native runs recorded by their owners in order, a QRhi
texture a pass writes moved into unordered access and back; with the game and the module: the sea's, the rivers'
and the coast waves' shipped shaders bound into pipelines on Windows' software rasteriser, and an island's sea drawn
natively in the island view."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from tests.render.renderfakes import native_modules

from annotoolbox.infra.dxc import SBinding
from annotoolbox.models.shaders.shadercache import SCachedShader
from annotoolbox.render import gamesea, renderstates, terrainnative, waternative


class FakeNatives:
    """Shaders by entry and their reflections, as a variant of the cache holds them."""

    def __init__(self, shaders: dict, reflections: dict, calls: tuple) -> None:
        self._shaders, self._reflections = shaders, reflections
        self._techniques = {"T": SimpleNamespace(calls=calls)}

    def variant(self, stem, vf="", switches=()):
        return (stem, switches)

    def techniques(self, stem):
        return self._techniques

    def shaders(self, v):
        return self._shaders

    def call(self, v, entry, args=""):
        return next(s for s in self._shaders.values() if s.name == entry)

    def reflection(self, s):
        return self._reflections[s.bytecode]


def _reflection(*bindings) -> SimpleNamespace:
    return SimpleNamespace(bindings=[SBinding(n, "texture", r, 1, 1, dimension=4) for n, r in bindings], cbuffers=[])


def test_the_vertex_shader_is_the_one_that_binds_as_the_pixel_shader_does():
    shaders = {"vsRiver": SCachedShader("vsRiver", (), b"lava"), "vsRiver#1": SCachedShader("vsRiver", (), b"river"),
               "psRiver": SCachedShader("psRiver", (), b"ps")}  # fmt: skip
    reflections = {b"lava": _reflection(("cWavesElevation", 8)), b"river": _reflection(("cRiverGradientsRO", 9)),
                   b"ps": _reflection(("cPhysicalWavesMap0", 8), ("cRiverGradientsRO", 9))}  # fmt: skip
    natives = FakeNatives(shaders, reflections, (("vs", "vsRiver", ""), ("ps", "psRiver", "")))
    vs, ps = waternative.pass_shaders(natives, "water_inland_water", (), "T", ("vsRiver", "psRiver"))
    assert vs.bytecode == b"river" and ps.bytecode == b"ps"  # the first one binds t8 to another map
    natives._techniques["T"] = SimpleNamespace(calls=(("vs", "vsRiver", ""),))
    with pytest.raises(waternative.CNativeError):
        waternative.pass_shaders(natives, "water_inland_water", (), "T", ("vsRiver", "psRiver"))


class FakeOwner:
    def __init__(self, fails: bool = False) -> None:
        self.m_error, self.fails, self.calls = "", fails, []

    def record(self, command_buffer, *args) -> None:
        self.calls.append(args)
        if self.fails:
            raise RuntimeError("refused")


def test_a_runs_draws_go_to_their_owners_in_order_and_a_failing_owner_stops():
    water, objects = FakeOwner(), FakeOwner(fails=True)
    frame = waternative.SFrameWater(water, objects)
    sea, lake = SimpleNamespace(name="sea"), SimpleNamespace(name="lake")
    runs = frame.runs([lake, sea])
    assert all(r.m_native for r in runs) and [r.m_model for r in runs] == [lake, sea]
    part = SimpleNamespace(m_native=True)
    frame.record("cb", [*runs, part, part], "camera", [], {}, (4, 4))
    assert water.calls == [([lake, sea], "camera", [], {}, (4, 4))]
    assert objects.calls[0][:2] == ("transparent", [part, part]) and objects.m_error == "RuntimeError: refused"
    frame.record("cb", [part], "camera", [], {}, (4, 4))
    assert len(objects.calls) == 1  # off until its owner says so and drops it
    assert waternative.SFrameWater(None, objects).runs([sea]) == [sea]  # no native water: the current path's


def test_a_texture_a_pass_writes_goes_into_unordered_access_and_back():
    bridge = object.__new__(terrainnative.CBridge)
    bridge.m_reads, bridge.m_writes = {1: terrainnative.SHADER_READ, 2: 0x400}, {3: terrainnative.SHADER_READ}
    before, after = bridge.before(), bridge.after()
    assert (2, 0x400, terrainnative.SHADER_READ) in before and (3, terrainnative.SHADER_READ, 0x8) in before
    assert {(r, b, a) for r, a, b in before} == set(after) and len(before) == 2


def test_the_seas_draw_finds_its_maps_before_the_frames():
    model = object.__new__(gamesea.CSeaModel)
    model.m_lent, model.m_own = {"cOceanFoamMap": "waves"}, {"cTerrainSDF": "own"}
    shared = {"cOceanFoamMap": "frame", "cColorBufferCopy": "copy"}
    assert [model.lookup(n, shared) for n in ("cOceanFoamMap", "cTerrainSDF", "cColorBufferCopy", "x")] == [
        "waves", "own", "copy", None]  # fmt: skip


@pytest.mark.xdist_group("island_view")
def test_the_water_binds_the_shipped_shaders_on_the_software_rasteriser():
    from tests.render.renderfakes import native_module

    natives = native_modules()
    native_module()
    from annotoolbox.render import nativegpu

    waternative.shaders(natives)  # every technique the current path draws, both variants
    gpu = nativegpu.own_device(adapter=-2)
    water = waternative.CNativeWater(gpu, natives)
    calls = natives.techniques(waternative.SEA)["PatchInner"]
    state = renderstates.pass_state(calls.state)
    state = renderstates.SPassState(state.depth_test, state.depth_write, state.blends, writes=state.writes,
                                   stencil=renderstates.stencil_of(calls.state))  # fmt: skip
    program = SimpleNamespace(
        m_vertex_stage=SimpleNamespace(entry="vsOcean"), m_pixel_stage=SimpleNamespace(entry="psOcean")
    )
    sea = SimpleNamespace(m_program=program, m_switches=waternative.PHYSICAL, m_state=state, mesh=gamesea.grid(5))
    tech = water.technique(sea)
    assert water.technique(sea) is tech and tech.state["stencil"] and tech.state["stencil_func"] == "not_equal"
    pipeline, constant = water.pipeline(tech, sea.mesh)
    river = SimpleNamespace(m_program=SimpleNamespace(m_vertex_stage=SimpleNamespace(entry="vsRiver"),
                                                      m_pixel_stage=SimpleNamespace(entry="psRiver")),
                            m_switches=waternative.EGYPT, m_state=renderstates.SPassState(depth_write=False))  # fmt: skip
    _p, _c = water.pipeline(water.technique(river), gamesea.grid(3))  # inputs the mesh lacks read a constant
    assert pipeline is not None and constant.size >= 16
    shader = natives.call(natives.variant(waternative.WAVES), waternative.WAVES_ENTRY)
    waves = water._make((shader,), ("cs",))
    assert {i.kind for spec in waves.plan.layouts for i in spec.items} >= {"rwtexture", "texture", "cbuffer"}
    assert gpu.compute_pipeline(waves.shaders[0], waves.layouts).compute
    water.release()
    assert gpu.errors == 0, gpu.messages()


DRAW = """
import json, sys
sys.path.insert(0, "scripts")
import native_compare as nc
from annotoolbox.editor import editorapp
from annotoolbox.editor.editsession import CEditSession
app = editorapp.CApp()
app.open("anno117", nc.island_path(app.files(), "roman_island_small_01"))
session = CEditSession(json.loads(app.m_editor.island_json()), app.m_editor.edits())
session.finish_loading()
cams = nc.cameras(session)
cams.pop("close")
pictures, numbers = nc.one_way(session, app.m_editor, cams, (320, 180), 1, 600.0, "water")
print(json.dumps({"nodes": numbers["nodes"], "said": numbers["said"], "failed": numbers["failed"]}))
"""


def test_an_islands_sea_draws_natively_in_the_island_view():
    native_modules()
    from tests.render.renderfakes import native_module, render_backends, run_child

    native_module()
    if "d3d12" not in render_backends():
        pytest.skip("no Direct3D 12 device")
    got = run_child(DRAW)
    assert not got["failed"] and not got["said"], got
    assert got["nodes"]["whole"]["water_native"] > 0, got  # the sea by the shipped ocean shader


def _keyed_water(is_verified: bool = True):
    """A water backend with only what ``_bytes`` reads (no device): the keyed buffers on."""
    water = object.__new__(waternative.CNativeWater)
    water.m_is_keyed, water.m_is_verified, water.m_frame = True, is_verified, 0
    water._m_held, water._m_layouts = {}, {}
    return water


def _water_buffer():
    from annotoolbox.infra.dxc import SConstantBuffer, SVariable

    members = [
        SVariable("cTimer", 0, 16, "float4", 1, 4),
        SVariable("cWaveTime", 16, 4, "float", 1, 1),
        SVariable("cLightDir", 32, 12, "float3", 1, 3),
        SVariable("cSea", 48, 12, "float3", 1, 3),
    ]
    return SConstantBuffer("cbWater", 64, members)


def _frame_fill(light: list, key: tuple | None = ("light",)):
    def fill(constants) -> None:
        constants.set("cLightDir", light)

    if key is not None:
        fill.frame_key = key
    return fill


def _water_camera(x: float):
    import numpy as np

    from annotoolbox.render import gameshader

    return gameshader.SCamera(np.array([x, 0.0, 0.0]), np.identity(4), np.identity(4), 0.1, 10.0, (4, 4))


def test_a_kept_water_buffer_is_written_only_where_its_values_changed(monkeypatch):
    from annotoolbox.render import gameshader

    water, buffer, camera = _keyed_water(is_verified=False), _water_buffer(), _water_camera(0.0)
    fill, sea = _frame_fill([0.5, 0.5, 0.5]), [4.0, 5.0, 6.0]

    def values(seconds: float) -> dict:
        return {"cTimer": [seconds, 0.0, seconds, seconds], "cWaveTime": seconds, "cSea": sea}

    first = water._bytes((1, "cbWater"), buffer, (camera, None, None), [fill], values(1.0))
    written, real = [], gameshader.CConstants.set
    monkeypatch.setattr(
        gameshader.CConstants, "set", lambda self, path, value: written.append(path) or real(self, path, value)
    )
    second = water._bytes((1, "cbWater"), buffer, (camera, None, None), [fill], values(2.0))
    assert written == ["cTimer", "cWaveTime"]  # the light, the camera and the sea's value stood
    assert second != first and second == water._built(buffer, camera, [fill], values(2.0), None)
    written.clear()
    assert water._bytes((1, "cbWater"), buffer, (camera, None, None), [fill], values(2.0)) == second and written == []


def test_a_kept_water_buffer_is_made_again_when_its_camera_fill_or_values_change():
    water, buffer = _keyed_water(), _water_buffer()
    values, slot = {"cTimer": [1.0, 0.0, 1.0, 1.0], "cWaveTime": 1.0}, (1, "cbWater")
    water._bytes(slot, buffer, (_water_camera(0.0), None, None), [_frame_fill([1.0] * 3)], values)
    held = water._m_held[slot]
    water._bytes(slot, buffer, (_water_camera(5.0), None, None), [_frame_fill([1.0] * 3)], values)
    assert (
        water._m_held[slot] is not held
    )  # the camera moved: the light's fill reads it, whatever members the buffer holds
    held = water._m_held[slot]
    water._bytes(slot, buffer, (_water_camera(5.0), None, None), [_frame_fill([2.0] * 3, ("light", 2))], values)
    assert water._m_held[slot] is not held  # another fill key
    held = water._m_held[slot]
    water._bytes(
        slot, buffer, (_water_camera(5.0), None, None), [_frame_fill([2.0] * 3, ("light", 2))], {"cWaveTime": 1.0}
    )
    assert water._m_held[slot] is not held and set(water._m_held[slot].values) == {"cWaveTime"}  # other values
    assert "cSea" not in water._m_held[slot].values


def test_a_fill_without_a_key_keeps_nothing_and_a_wrong_key_is_caught_by_the_verify_switch():
    water, buffer, camera = _keyed_water(), _water_buffer(), _water_camera(0.0)
    values = {"cWaveTime": 1.0}
    water._bytes((1, "cbWater"), buffer, (camera, None, None), [_frame_fill([1.0] * 3, None)], values)
    assert water._m_held == {}  # no key: made afresh every frame, as before
    water._bytes((2, "cbWater"), buffer, (camera, None, None), [_frame_fill([1.0] * 3)], values)
    with pytest.raises(AssertionError, match="cbWater"):  # the light changed, its key did not
        water._bytes((2, "cbWater"), buffer, (camera, None, None), [_frame_fill([9.0] * 3)], values)
    off = _keyed_water(is_verified=False)
    kept = off._bytes((2, "cbWater"), buffer, (camera, None, None), [_frame_fill([1.0] * 3)], values)
    assert (
        off._bytes((2, "cbWater"), buffer, (camera, None, None), [_frame_fill([9.0] * 3)], values) == kept
    )  # as keyed


def test_the_kept_water_buffers_go_after_the_frames_in_flight():
    water, buffer, camera = _keyed_water(), _water_buffer(), _water_camera(0.0)
    water._bytes((1, "cbWater"), buffer, (camera, None, None), [_frame_fill([1.0] * 3)], {"cWaveTime": 1.0})
    water._m_meshes, water.m_drawn = {}, 0
    water._m_buffers = SimpleNamespace(let_go=lambda frame: [])
    water.m_bridge = SimpleNamespace(end_frame=lambda: [])
    water._m_sets = SimpleNamespace(let_go=lambda gone: None)
    for _ in range(waternative.KEEP_FRAMES):
        water.end_frame()
    assert (1, "cbWater") in water._m_held
    water.end_frame()
    water.end_frame()
    assert water._m_held == {}


def test_the_keyed_water_is_off_unless_asked_for(monkeypatch):
    monkeypatch.delenv(waternative.KEYED_ENV, raising=False)
    assert not waternative._is_keyed()
    monkeypatch.setenv(waternative.KEYED_ENV, "1")
    assert waternative._is_keyed()


def test_a_kept_water_buffer_follows_the_fills_clock_with_the_members_it_moves():
    water, buffer, camera = _keyed_water(), _water_buffer(), _water_camera(0.0)
    seconds = {"now": 1.0}

    def fill(constants) -> None:
        constants.set("cLightDir", [0.5, 0.5, 0.5])
        constants.set("cSea", [seconds["now"]] * 3)  # the member the clock decides

    fill.frame_key, fill.frame_clock, fill.frame_move = ("light",), 1.0, lambda c: c.set("cSea", [seconds["now"]] * 3)
    slot, values = (1, "cbWater"), {"cWaveTime": 1.0}
    water._bytes(slot, buffer, (camera, None, None), [fill], values)
    held = water._m_held[slot]
    for step in (2.0, 3.0):
        seconds["now"], fill.frame_clock = step, step
        data = water._bytes(slot, buffer, (camera, None, None), [fill], values)  # verified: equal to a fresh build
        assert water._m_held[slot] is held and held.clock == (step,)
    assert data == water._built(buffer, camera, [fill], values, None)


def test_a_kept_water_buffer_equals_a_fresh_one_with_the_real_lights_and_clouds_fills(monkeypatch):
    """The keyed buffers rest on the keys the light's and the clouds' fills give (``gameframe.fill_key``): the real
    ``CDeferredShading.fill`` and ``CClouds.fill`` write a buffer over several frames of a moving clock and camera
    with the verify switch on, which makes every kept buffer afresh as well and raises on a difference."""
    import numpy as np

    from annotoolbox.infra.dxc import SConstantBuffer, SVariable
    from annotoolbox.render import gameclouds, gameframe, gamelight, gameshader, gameshadow

    def variable(name: str, offset: int, size: int, kind: str, columns: int) -> SVariable:
        return SVariable(name, offset, size, kind, 1, columns)

    members = [variable("cSunDirection", 0, 12, "float3", 3), variable("cDayNight", 16, 16, "float4", 4),
               variable("cTimeOfDay", 32, 16, "float4", 4), variable("cFrustumPos", 48, 8, "float2", 2),
               variable("cWeatherScroll", 56, 8, "float2", 2), variable("cCloudNoiseScroll", 64, 12, "float3", 3),
               variable("cCloudCurlScroll", 80, 12, "float3", 3), variable("cGlobalFlags", 96, 4, "uint", 1),
               variable("cAmbientLightFactor", 100, 4, "float", 1), variable("cViewport", 112, 16, "int4", 4),
               variable("cCloudLayerHeight", 128, 4, "float", 1)]  # fmt: skip
    buffer = SConstantBuffer("cbShading", 144, members)
    lighting = gamelight.CDeferredShading.__new__(gamelight.CDeferredShading)
    lighting.m_cube_log2 = 5.0
    clouds = gameclouds.CClouds.__new__(gameclouds.CClouds)
    clouds.m_ambient, clouds.m_wind, clouds.m_seconds = {"cCloudAlbedo": [1.0, 1.0, 1.0]}, gameclouds.CALM, 0.0
    clouds._m_ambient_key, clouds._m_scroll = gameshader.value_key((("cCloudAlbedo", (1.0, 1.0, 1.0)),)), (None, {})
    sky = gamelight.SSky((0.0, 1.0, 0.0), (1.0, 1.0, 1.0), ((0.0, 0.0, 0.0),) * 9)
    extras = gamelight.SExtras(gameshadow.SCascades((), np.zeros(3), 100.0, is_gpu=True, used=3), None, clouds)
    water, slot = _keyed_water(is_verified=True), (1, "cbShading")
    held, seen = None, []
    for seconds, x in ((1.0, 0.0), (2.0, 0.0), (3.0, 0.0), (3.0, 5.0), (4.0, 5.0)):
        camera, clouds.m_seconds = _water_camera(x), seconds

        def fill(constants, camera=camera) -> None:
            lighting.fill(constants, camera, sky, extras)

        names = ("frame_key", "frame_clock", "frame_move")
        fill.__dict__.update(zip(names, gameframe.fill_key(lighting, camera, sky, extras, None, None), strict=True))
        data = water._bytes(slot, buffer, (camera, None, None), [fill], {"cViewport": [0, 0, 8, 8]})
        assert data == water._built(buffer, camera, [fill], {"cViewport": [0, 0, 8, 8]}, None)
        seen.append(data)
        if (seconds, x) in ((2.0, 0.0), (3.0, 0.0), (4.0, 5.0)):
            assert water._m_held[slot] is held  # kept: only the clock's members were written
        held = water._m_held[slot]
    assert len({bytes(data) for data in seen}) == 5  # the clock and the camera really moved its members
