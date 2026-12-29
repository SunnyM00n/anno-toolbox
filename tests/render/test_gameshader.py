"""The game-shader path: the engine's HLSL bound the way QRhi binds (structured buffers, the bindless table, vertex
semantics), constant buffers written by member path, material defaults read from a description, and (with an
installed Anno 117 in ``ANNO117_DIR``) a model drawn by the game's shaders on Direct3D 12."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, field

import numpy as np
import pytest

from annotoolbox.infra.i18n import tr
from annotoolbox.paths import REPO_ROOT
from annotoolbox.render import gameadapt, gameshadow
from annotoolbox.render import gameshader as gs

ENGINE = """
struct CameraData { float4x4 MtxView; float4 CamPosition; };
struct VSIn
{
    float3 Position : SV_Position;
    float4 Normal : NORMAL0;
    float2 TexCoord : TEXCOORD0;
};
StructuredBuffer<CameraData> cCameraBuffer : register(t59, space0);
Texture2D cBindlessTextures[] : register(t0, space1);
cbuffer cbModel : register(b1) { uint cModelPerFrameDataOffset; };
float Lod(in Texture2D tex, in SamplerState s, in float2 uv);
float4 Pick(StructuredBuffer<CameraData> cams, uint i) { return cams[i].CamPosition; }
float Lod(in Texture2D tex, in SamplerState s, in float2 uv)
{
    return tex.CalculateLevelOfDetailUnclamped(s, uv);
}
void vsMain(in VSIn input, uint id : SV_VertexID, out float4 pos : SV_Position)
{
    Texture2D t = cBindlessTextures[id + 1];
    pos = Pick(cCameraBuffer, 0) + cBindlessTextures[0].SampleLevel(cLinearWrapSampler, input.TexCoord, 0);
}
"""


def test_the_engines_bindings_become_qrhis():
    out = gameadapt.adapt(ENGINE, "vsMain", is_vertex=True)
    h = out.hlsl
    assert "space" not in h and "register(b1)" not in h
    assert "cbuffer cb_cCameraBuffer { CameraData cCameraBuffer[3]; };" in h
    assert "CameraData cams[3]" in h  # a parameter takes the buffer's array
    assert "BindlessTex t = BindlessAt(id + 1);" in h and "BindlessAt(0).SampleLevel(" in h
    assert "cBindlessTextures" not in h and "Texture2DArray cBindless5;" in h
    assert h.count("float Lod(in BindlessTex tex") == 2  # a copy of the prototype and of the definition
    assert [(i.name, i.semantic, i.location) for i in out.inputs] == [
        ("Position", "SV_Position", 0), ("Normal", "NORMAL0", 1), ("TexCoord", "TEXCOORD0", 2)
    ]  # fmt: skip
    assert "float3 Position : TEXCOORD0" in h and "uint id : SV_VertexID" in h


@dataclass
class Var:
    name: str
    offset: int
    size: int
    type: str = ""
    elements: int = 0
    members: list = field(default_factory=list)


@dataclass
class Buffer:
    name: str
    size: int
    variables: list


def test_constants_are_written_by_member_path():
    camera = Var("cCameraBuffer", 0, 240, "CameraData", 3, [Var("MtxView", 0, 64, "float4x4"),
                                                           Var("CamPosition", 64, 16, "float4")])  # fmt: skip
    c = gs.CConstants(Buffer("cb", 256, [camera, Var("cFlags", 240, 4, "uint")]))
    m = np.arange(16, dtype=float).reshape(4, 4)
    assert c.set("cCameraBuffer[1].MtxView", m) and c.set("cCameraBuffer[2].CamPosition", [1, 2, 3, 4])
    assert c.set("cFlags", 0xFFFFFFFF) and not c.set("cMissing", 1)
    stored = np.frombuffer(bytes(c.m_data[80:144]), "f4").reshape(4, 4)
    assert np.array_equal(stored, m.T)  # column-major, as the engine's MUL(v, M) reads it
    assert np.frombuffer(bytes(c.m_data[224:240]), "f4").tolist() == [1, 2, 3, 4]
    assert np.frombuffer(bytes(c.m_data[240:244]), "u4")[0] == 0xFFFFFFFF


def test_a_replayed_writer_runs_once_while_its_tokens_content_stands(monkeypatch):
    """``replay`` compares plain values, bytes and tuples by content (a content key made anew each call still hits)
    and anything else by identity; a token that changes packs the writer's bytes again."""
    monkeypatch.setattr(gs, "_replayed", {})
    layout = Buffer("cb", 16, [Var("cSun", 0, 16, "float4")])
    runs = []

    def write(constants, value) -> None:
        runs.append(value)
        constants.set("cSun", [value, 0.0, 0.0, 1.0])

    shared = object()
    for value, token in ((1.0, ("a", b"\x01", (2, (3.0,)), shared)), (1.0, ("a", b"\x01", (2, (3.0,)), shared)),
                         (2.0, ("a", b"\x02", (2, (3.0,)), shared)), (3.0, ("a", b"\x02", (2, (3.0,)), object()))):  # fmt: skip
        constants = gs.CConstants(layout)
        gs.replay(constants, "sun", token, lambda c, value=value: write(c, value))
        assert np.frombuffer(bytes(constants.m_data), "f4").tolist() == [value, 0.0, 0.0, 1.0]
    assert sorted(set(runs)) == [1.0, 2.0, 3.0] and runs.count(1.0) == 2  # packed once each: two writes a capture


def test_the_clouds_constants_are_those_written_one_by_one(monkeypatch):
    """``CClouds.fill`` packs the still part once and writes the camera's place and the time's scroll each call: the
    bytes are those of every constant written by name, for another camera and time too."""
    from annotoolbox.render import gameclouds

    monkeypatch.setattr(gs, "_replayed", {})
    layout = Buffer("cb", 64, [Var("cGlobalFlags", 0, 4, "uint"), Var("cCloudLayerHeight", 4, 4, "float"),
                               Var("cFrustumPos", 8, 8, "float2"), Var("cCloudNoiseScroll", 16, 12, "float3"),
                               Var("cWeatherScroll", 32, 8, "float2"), Var("cCloudCoverage", 40, 4, "float"),
                               Var("cSSCUpdateFactor", 44, 4, "float")])  # fmt: skip
    clouds = object.__new__(gameclouds.CClouds)
    clouds.m_ambient, clouds.m_wind = {"cCloudCoverage": 0.4, "weather": 1}, gameclouds.SWind(0.3, 2.0)
    clouds._m_ambient_key, clouds._m_scroll = gs.value_key(tuple(sorted(clouds.m_ambient.items()))), (None, {})
    for seconds, eye in ((0.0, (1.0, 2.0, 3.0)), (12.5, (4.0, 5.0, 6.0)), (12.5, (7.0, 8.0, 9.0))):
        clouds.m_seconds = seconds
        camera = gs.SCamera(np.array(eye), np.identity(4), np.identity(4), 1.0, 10.0, (8, 8))
        got, want = gs.CConstants(layout), gs.CConstants(layout)
        clouds.fill(got, camera)
        want.set("cGlobalFlags", gameclouds.GCF_CLOUDS)
        for key, value in gameclouds.constants(camera, clouds.m_ambient, seconds, clouds.m_wind).items():
            want.set(key, value)
        assert bytes(got.m_data) == bytes(want.m_data)


def test_a_material_descriptions_defaults_and_the_configs_values():
    pytest.importorskip("PySide6")  # the module hands its result to the QRhi draw
    from annotoolbox.render import shaderview

    fxm = """material ModelCommon {
    color cDiffuseColor { name = "x", default = color(1.0), }
    float2 cTexTiling { default = float2(2.0, 3.0), }
    bool cTexFlipU { default = true, }
    Texture2D cModelDiffTex { default = "data/a.png", }
    float cOpacity { default = 0.5, } }"""
    defaults = shaderview.material_defaults(fxm)
    assert defaults == {"cDiffuseColor": [1.0] * 4, "cTexTiling": [2.0, 3.0], "cTexFlipU": 1, "cOpacity": 0.5}
    values = {"cDiffuseColor.r": "0.5", "cOpacity": "1"}
    assert shaderview.config_value("cDiffuseColor", defaults["cDiffuseColor"], values) == [0.5, 1.0, 1.0, 1.0]
    assert shaderview.config_value("cOpacity", 0.5, values) == 1.0
    # a component left empty keeps its default, as a number left empty does (it raised: the group fell to our look)
    blank = {"cDiffuseColor.r": "", "cDiffuseColor.g": "0.25", "cTexTiling.x": "4", "cTexTiling.y": "", "cOpacity": ""}
    assert shaderview.config_value("cDiffuseColor", defaults["cDiffuseColor"], blank) == [1.0, 0.25, 1.0, 1.0]
    assert shaderview.config_value("cTexTiling", defaults["cTexTiling"], blank) == [4.0, 3.0]
    assert shaderview.config_value("cOpacity", 0.5, blank) == 0.5


GAME_FRAME = """
import sys
sys.argv = ["rhi_spike.py", "--anno117", %r, "--shot", %r, "--size", "160x120"]
sys.path.insert(0, "scripts")
import rhi_spike
sys.exit(rhi_spike.main())
"""


def test_a_model_is_drawn_by_the_games_own_shaders(tmp_path):
    root = os.environ.get("ANNO117_DIR")
    if not root or sys.platform != "win32":
        pytest.skip("needs an installed Anno 117 (ANNO117_DIR) on Windows")
    repo = REPO_ROOT
    if not (repo / "scripts" / "rhi_spike.py").is_file():
        pytest.skip("the spike script is not in this tree")
    shot = tmp_path / "barrel.png"
    env = {**os.environ, "QT_QPA_PLATFORM": "windows", "PYTHONPATH": str(repo / "src")}
    done = subprocess.run([sys.executable, "-c", GAME_FRAME % (root, str(shot))], cwd=repo, env=env,
                          capture_output=True, text=True, timeout=600)  # fmt: skip
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    from PIL import Image

    px = np.asarray(Image.open(shot).convert("RGB"), int)
    assert (np.abs(px - px[0, 0]).sum(axis=2) > 30).mean() > 0.05  # the model covers part of the view


def test_a_meshs_stored_elements_feed_the_inputs_by_semantic():
    pytest.importorskip("PySide6")
    from annotoolbox.render import gamedraw

    # P4h at 0, N4b at 8, T2h at 12: 16 bytes a vertex, two vertices
    pos = np.array([[1, 2, 3, 1], [4, 5, 6, 1]], "<f2").tobytes()
    rows = [pos[k * 8 : k * 8 + 8] + bytes([128, 255, 128, 0]) + np.array([0.5, 0.25], "<f2").tobytes() for k in (0, 1)]
    mesh = gamedraw.CMesh(b"".join(rows), 16, ((0, 6, 4, 0), (1, 5, 1, 8), (4, 6, 2, 12)), np.arange(3), 2)
    assert mesh.positions().tolist() == [[1, 2, 3], [4, 5, 6]]
    inputs = [gameadapt.SInput("Position", "float3", "SV_Position", 0), gameadapt.SInput("Normal", "float4", "NORMAL0", 1),
              gameadapt.SInput("Tangent", "float4", "TANGENT0", 2), gameadapt.SInput("TexCoord", "float2", "TEXCOORD0", 3),
              gameadapt.SInput("Color", "float4", "COLOR0", 4)]  # fmt: skip
    fill, attrs = gamedraw.vertex_input(mesh, inputs)
    got = [(a.binding(), a.location(), a.offset()) for a in attrs]
    assert got == [(0, 0, 0), (0, 1, 8), (1, 2, 0), (0, 3, 12), (1, 4, 4)]  # what the mesh lacks reads a constant
    assert fill == bytes([0, 0, 0, 0, 255, 255, 255, 255]) * 2  # a tangent of zero, a white colour


def test_the_place_and_a_skins_joints_become_the_engines_bone_rows():
    bones = Var("cCurrBoneMatrixBuffer", 0, 48 * 4, "float4x3", 4)
    c = gs.CConstants(Buffer("cb", 48 * 4, [bones]))
    world = np.identity(4)
    world[:3, 3] = (5, 6, 7)
    joint = np.identity(4)
    joint[0, 3] = 1.0
    gs.fill_instance(c, world, np.stack([np.identity(4), joint]))
    second = np.frombuffer(bytes(c.m_data[48:96]), "f4").reshape(3, 4)  # the columns of the 4 x 3 row matrix
    assert second[0].tolist() == [1, 0, 0, 6] and second[1].tolist() == [0, 1, 0, 6]  # x moved by 5 + 1
    assert np.frombuffer(bytes(c.m_data[0:48]), "f4").reshape(3, 4)[0, 3] == 5


def test_the_reversed_projection_puts_the_near_plane_at_one():
    m = gs.perspective(1.0, 1.5, 0.5, 100.0, is_reversed=True)
    for z, depth in ((-0.5, 1.0), (-100.0, 0.0)):
        clip = np.array([0, 0, z, 1.0]) @ m
        assert clip[2] / clip[3] == pytest.approx(depth)
    std = gs.perspective(1.0, 1.5, 0.5, 100.0)
    clip = np.array([0, 0, -7.0, 1.0])
    assert (clip @ std)[2] / (clip @ std)[3] == pytest.approx(1 - (clip @ m)[2] / (clip @ m)[3])


def test_declared_textures_keep_their_kind():
    hlsl = "Texture2D<uint>  cIndex;\nTextureCube cSky;\nRWTexture2D<float3> cOut;\nTexture2DArray cAreas;\n"
    assert gameadapt.declared_types(hlsl) == {"cIndex": "Texture2D<uint>", "cSky": "TextureCube",
                                       "cOut": "RWTexture2D<float3>", "cAreas": "Texture2DArray"}  # fmt: skip


def test_the_gbuffer_technique_and_a_materials_first_values():
    pytest.importorskip("PySide6")
    from annotoolbox.formats.fxeffect import SEffect, SShaderCall, STechnique
    from annotoolbox.render import shaderview

    vs, ps = SShaderCall("vs", "6_2", "vsModel"), SShaderCall("ps", "6_2", "psModelDeferred")
    effect = SEffect("", [STechnique("ModelDepthPrepass", (), [vs]), STechnique("ModelDeferred", ("X",), [vs, ps])])
    tech, got_vs, got_ps = shaderview.gbuffer_calls(effect)
    assert tech.name == "ModelDeferred" and (got_vs, got_ps) == (vs, ps)
    with pytest.raises(shaderview.CNoGBufferPass):
        shaderview.gbuffer_calls(SEffect("", [STechnique("CutOut", (), [vs, ps])]))
    assert shaderview.first_values([("A", "1"), ("B", "2"), ("A", "3")]) == {"A": "1", "B": "2"}
    assert shaderview.effect_of(8) == "model_pbr" and shaderview.effect_of(999) is None


def test_the_sky_cube_is_the_sky_lights_radiance():
    pytest.importorskip("PySide6")
    from annotoolbox.render import gamelight

    sh = [(1.0, 1.0, 1.0), (0.5, 0.5, 0.5)] + [(0.0, 0.0, 0.0)] * 7  # brighter up (c1 is y)
    levels = gamelight.sky_cube(sh, 8)
    assert len(levels) == 4 and all(len(faces) == 6 for faces in levels)
    up, down = levels[0][2].astype(float).mean(), levels[0][3].astype(float).mean()
    assert up > down
    flat = gamelight.sh_radiance([(2.0, 2.0, 2.0)] + [(0.0, 0.0, 0.0)] * 8, np.array([[0.0, 1.0, 0.0]]))
    assert flat[0].tolist() == pytest.approx([0.56419] * 3, abs=1e-4)


VIEWER_SHADERS = """
import json
from pathlib import Path
import numpy as np
from PySide6.QtWidgets import QApplication
from annotoolbox.sources import gametree
from annotoolbox.modelkit import modelscene
from annotoolbox.modelkit.modelfiles import CModelFiles
from annotoolbox.modelkit.modelrender import SViewState
from annotoolbox.modelkit.widgets.modelview import rhi_picture
app = QApplication([])
tree = gametree.open_game("anno117", Path(%r))
scene = modelscene.build(tree, "data/base/graphics/library/props/storage/barrels/barrel_01.cfg", "anno117")
out = {}
for look in ("editor", "shaders"):
    img = rhi_picture(CModelFiles(tree), scene, SViewState(look=look, particles=False), (160, 120), "d3d12", 600)
    out[look] = np.array([[img.pixelColor(x, y).getRgb()[:3] for x in range(160)] for y in range(120)], float).tolist()
print(json.dumps(out))
"""


def test_the_viewer_draws_a_config_by_the_games_own_shaders():
    root = os.environ.get("ANNO117_DIR")
    if not root or sys.platform != "win32":
        pytest.skip("needs an installed Anno 117 (ANNO117_DIR) on Windows")
    repo = REPO_ROOT
    env = {**os.environ, "QT_QPA_PLATFORM": "windows", "PYTHONPATH": str(repo / "src")}
    done = subprocess.run([sys.executable, "-c", VIEWER_SHADERS % root], cwd=repo, env=env, capture_output=True,
                          text=True, timeout=900)  # fmt: skip
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    import json

    got = {k: np.asarray(v) for k, v in json.loads(done.stdout.splitlines()[-1]).items()}
    assert got["shaders"].std() > 5.0  # the barrel drawn
    assert np.abs(got["shaders"] - got["editor"]).mean() > 0.5  # by other shaders than our plain look's


def test_without_a_shader_compiler_the_look_says_where_to_get_one(monkeypatch):
    pytest.importorskip("PySide6")
    import time
    from types import SimpleNamespace

    from annotoolbox.infra import dxc
    from annotoolbox.render import gamepass

    def missing(anno117=None):
        raise dxc.CDxcMissing("no DXC found")

    monkeypatch.setattr(dxc.CDxc, "find", missing)
    rhi = SimpleNamespace(backendName=lambda: "D3D12")
    renderer = SimpleNamespace(m_ctx=SimpleNamespace(m_rhi=rhi, native_pass=None),
                               m_files=SimpleNamespace(m_files=SimpleNamespace(m_game="anno117", m_folder=None)))  # fmt: skip
    gp = gamepass.CGamePass(renderer)
    for _ in range(200):
        why = gp.why_not()
        if why:
            break
        time.sleep(0.01)
    assert tr("common.dxc_where_get").split(" are in")[0] in why
    renderer.m_files.m_files.game = "anno1800"
    assert "Anno 117" in gp.why_not()
    gp.release()


def test_a_variants_text_is_the_effects_with_its_defines_in_front():
    pytest.importorskip("PySide6")
    from annotoolbox.formats import fxeffect
    from annotoolbox.render import shaderview

    files = {"data/shaders/fx/a.fx": b'#include "b.fxh"\nfloat4 ps() : SV_Target { return X; }\n',
             "data/shaders/fx/b.fxh": b"#define X 1\n"}  # fmt: skip
    source = object.__new__(shaderview.CShaderSource)
    source._m_bodies, source.m_descriptions = {}, []
    source._read = files.get
    for defines in ([("A", "1")], [("B", ""), ("C", "2")]):
        want = fxeffect.effect_source(files.get, "data/shaders/fx/a.fx", defines, [])
        assert source.source("data/shaders/fx/a.fx", defines) == want
    assert len(source._m_bodies) == 1  # the includes read once


def test_a_write_stays_inside_its_member_and_a_wider_matrix_gives_its_block():
    @dataclass
    class Row(Var):
        row_major: bool = False

    c = gs.CConstants(Buffer("cb", 128, [Var("cSun", 0, 12, "float3"), Var("cPower", 12, 4, "float"),
                                        Var("cBones", 16, 48, "float4x3"), Row("cRows", 64, 60, "float4x3", row_major=True)]))  # fmt: skip
    assert c.set("cPower", 5) and c.set("cSun", [1, 2, 3, 0])  # four values into a float3
    assert np.frombuffer(bytes(c.m_data[0:16]), "f4").tolist() == [1, 2, 3, 5]
    m = np.arange(16, dtype=float).reshape(4, 4)
    assert c.set("cBones", m)  # a 4x4 into a float4x3: its first three columns
    assert np.frombuffer(bytes(c.m_data[16:64]), "f4").reshape(3, 4).tolist() == m[:, :3].T.tolist()
    assert c.set("cRows", m)  # a row_major member is packed row by row
    rows = np.frombuffer(bytes(c.m_data[64:124]) + bytes(4), "f4").reshape(4, 4)
    assert rows[:, :3].tolist() == m[:, :3].tolist()


def test_the_forward_pass_releases_its_frame_and_light_textures():
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.render import forwardpass

    class Owned:
        released = 0

        def release(self):
            self.released += 1

    frame, clusters = Owned(), Owned()
    ctx = SimpleNamespace(_m_doomed=[])
    fp = forwardpass.CForwardPass(
        SimpleNamespace(m_ctx=ctx, m_files=SimpleNamespace(m_files=SimpleNamespace(m_game="anno2205")))
    )
    fp.m_frame, fp.m_clusters = frame, clusters
    fp.release()
    assert (frame.released, clusters.released) == (1, 1) and fp.m_frame is None and fp.m_clusters is None


def test_a_pass_stays_busy_while_a_group_waits_for_its_shaders():
    """The install's source read but a group's compile not asked for yet: the view keeps drawing, and an offscreen
    picture waits, instead of stopping on our look."""
    pytest.importorskip("PySide6")
    from types import SimpleNamespace

    from annotoolbox.render import forwardpass

    part = SimpleNamespace(banner=None, node="Files/0")
    renderer = SimpleNamespace(m_ctx=None, m_files=SimpleNamespace(m_files=SimpleNamespace(m_game="anno2205")),
                               m_scene=SimpleNamespace(m_parts=[part]))  # fmt: skip
    fp = forwardpass.CForwardPass(renderer)
    fp._model = lambda k, part, item: None  # still compiling
    _ready, _rest, waiting = fp._split([(part, {"key": 0}, None)])
    assert waiting == 1 and fp.busy() == 1  # the loaders are idle: the waiting group alone keeps it busy
    fp.release_scene()
    assert fp.busy() == 0


def test_the_games_record_names_the_pass_that_draws_it():
    from types import SimpleNamespace

    from annotoolbox.render import forwardpass, fxcpass, fxcpass1404, fxcpass1701, gamepass

    def renderer(game):
        return SimpleNamespace(m_files=SimpleNamespace(m_files=SimpleNamespace(m_game=game)))

    assert type(gamepass.make_pass(renderer("anno2070"))) is fxcpass.CFxcPass
    assert type(gamepass.make_pass(renderer("anno117"))) is gamepass.CGamePass
    assert type(gamepass.make_pass(renderer("anno2205"))) is forwardpass.CForwardPass
    assert type(gamepass.make_pass(renderer("anno1404"))) is fxcpass1404.CFxcPass1404
    assert type(gamepass.make_pass(renderer("anno1701"))) is fxcpass1701.CFxcPass1701
    assert type(gamepass.make_pass(renderer("anno1503"))) is gamepass.CGamePass  # none of its own: 117's says why not


@dataclass
class Typed(Var):
    rows: int = 0
    columns: int = 0


def test_a_structures_members_are_written_although_the_reflection_gives_them_no_size():
    """The reflection gives a structure's members no size (only a buffer's variables have one): a write into a
    member must still land, sized by the packing rules."""
    light = Typed("cLightBuffer", 0, 192, "LightData", members=[
        Typed("LgtDiffuse", 0, 0, "float3", rows=1, columns=3), Typed("Range", 12, 0, "float", rows=1, columns=1),
        Typed("SH", 16, 0, "float4", elements=9, rows=1, columns=4), Typed("Mtx", 160, 0, "float4x3", rows=4, columns=3),
    ])  # fmt: skip
    c = gs.CConstants(Buffer("cb", 256, [light]))
    assert c.set("cLightBuffer.LgtDiffuse", [1, 2, 3, 9]) and c.set("cLightBuffer.Range", 4)
    assert np.frombuffer(bytes(c.m_data[0:16]), "f4").tolist() == [1, 2, 3, 4]  # the float3 ends before Range
    assert c.set_rows("cLightBuffer.SH", [[k, k, k, 1] for k in range(9)])
    assert np.frombuffer(bytes(c.m_data[16 + 16 * 8 : 16 + 16 * 9]), "f4").tolist() == [8, 8, 8, 1]
    m = np.arange(16, dtype=float).reshape(4, 4)
    assert c.set("cLightBuffer.Mtx", m)  # three columns of four
    assert np.frombuffer(bytes(c.m_data[160:208]), "f4").reshape(3, 4).tolist() == m[:, :3].T.tolist()
    assert gs.size_of(light.members[2]) == 144 and gs.size_of(light.members[3]) == 48


class _Sampler:
    def __init__(self, args) -> None:
        self.args, self.compare = args, None

    def setAddressW(self, mode) -> None:
        pass

    def setTextureCompareOp(self, op) -> None:
        self.compare = op

    def create(self) -> None:
        pass


class _Rhi:
    def newSampler(self, *args) -> _Sampler:
        return _Sampler(args)


def test_117s_comparison_samplers_pass_where_the_reference_is_the_greater():
    from PySide6.QtGui import QRhiSampler

    from annotoolbox.models.shaders import fxstage
    from annotoolbox.render import gamedraw

    greater, less = QRhiSampler.CompareOp.GreaterOrEqual, QRhiSampler.CompareOp.LessOrEqual
    # the fixed samplers of 117's shaders, whoever binds them (the transparent models, the compute stages, the shading)
    for name in ("cLinearClampCmpSampler", "sPointClampCmp"):
        assert gamedraw.fixed_sampler(_Rhi(), name).compare == greater
    assert gamedraw.fixed_sampler(_Rhi(), "cLinearClampSampler").compare is None
    model = gamedraw.CGameModel.__new__(gamedraw.CGameModel)
    model.m_rhi, model.m_keep, model._m_tokens = _Rhi(), [], {}
    assert model._sampler("cLinearClampCmpSampler").compare == greater and len(model._m_tokens) == 1
    # the older games keep the plain default: an effect's own comparison sampler tests the other way
    desc = fxstage.SSampler("COMPARISON_MIN_MAG_MIP_LINEAR", compare=True)
    assert gamedraw.sampler_of(_Rhi(), desc).compare == less


def test_a_fixed_sampler_takes_its_address_mode_from_its_name_else_from_the_callers_default():
    from PySide6.QtGui import QRhiSampler

    from annotoolbox.models.shaders import fxstage
    from annotoolbox.render import gamedraw

    clamp, wrap = QRhiSampler.AddressMode.ClampToEdge, QRhiSampler.AddressMode.Repeat
    assert fxstage.sampler_named("cLinearWrapSampler", "CLAMP").address_u == "WRAP"
    assert fxstage.sampler_named("cLinearSampler").address_u == "WRAP"
    assert fxstage.sampler_named("cLinearSampler", "CLAMP").address_u == "CLAMP"
    assert gamedraw.fixed_sampler(_Rhi(), "cLinearWrapSampler", "CLAMP").args[3] == wrap
    assert gamedraw.fixed_sampler(_Rhi(), "cLinearClampSampler", "CLAMP").args[3] == clamp


def test_a_block_read_for_its_states_keeps_the_first_assignment_in_lower_case():
    from annotoolbox.models.shaders import fxstage

    hlsl = "BlendState Alpha { BlendEnable[0] = TRUE; SrcBlend = SRC_ALPHA;\n#ifdef OTHER\nSrcBlend = ONE;\n#endif\n};"
    assert fxstage.read_states(hlsl) == {"Alpha": {"blendenable[0]": "TRUE", "srcblend": "SRC_ALPHA"}}


def test_a_blend_factor_is_read_in_any_case_with_dest_for_dst():
    from PySide6.QtGui import QRhiGraphicsPipeline

    from annotoolbox.render import renderstates

    f = QRhiGraphicsPipeline.BlendFactor
    assert renderstates.blend_factor("SRC_ALPHA") == f.SrcAlpha == renderstates.blend_factor("src_alpha")
    assert renderstates.blend_factor("dest_alpha") == f.DstAlpha == renderstates.blend_factor("DST_ALPHA")
    assert renderstates.blend_factor("inv_dest_color") == f.OneMinusDstColor
    assert (
        renderstates.blend_factor("inv_src_color") == f.OneMinusSrcColor
    )  # the older table lacked both inverse colours
    assert renderstates.blend_factor("nonsense") == f.One and renderstates.blend_factor("nonsense", "ZERO") == f.Zero
    state = renderstates.pass_state(
        {"AlphaBlendEnable": "true", "SrcBlend[0]": "src_alpha", "DstBlend[0]": "x"}, targets=1
    )
    assert state.blends[0][0] == f.SrcAlpha


def test_the_shader_texts_brackets_come_from_the_effect_reader():
    from annotoolbox.formats import fxeffect
    from annotoolbox.render import rawbuffers

    assert gameadapt.fxeffect is fxeffect and rawbuffers.fxeffect is fxeffect
    assert rawbuffers.structured_size("struct S { float4 a; uint b; };", "S") == 20


def _rows_buffer() -> gs.CConstants:
    rows = Var("cPointLights", 0, 16 * 8, "float4", 8)
    cells = Var("cLightClusterBuffer", 128, 16 * 16, "uint2", 16)
    return gs.CConstants(Buffer("cb", 400, [rows, cells]))


def _packed_one_by_one(monkeypatch, name: str, values) -> bytes:
    """What the rows' bytes were before they were packed in one step: each row by ``_pack``."""
    reference = _rows_buffer()
    with monkeypatch.context() as patch:
        patch.setattr(gs.CConstants, "_set_plain_rows", lambda *_args: False)
        reference.set_rows(name, values)
    return bytes(reference.m_data)


def test_rows_of_plain_numbers_are_packed_in_one_step_with_the_bytes_each_row_gives(monkeypatch):
    floats = [[k, k + 0.5, -1.0, 1] for k in range(8)]  # ints among the floats
    cells = [[0, 3 | (2 << 11)]] * 16 + [[0xFFFFFFFF, -1]]  # one more than the array holds: cut
    for name, values in (("cPointLights", floats), ("cLightClusterBuffer", cells), ("cPointLights", floats[:5])):
        c = _rows_buffer()
        assert c.set_rows(name, values)
        assert bytes(c.m_data) == _packed_one_by_one(monkeypatch, name, values)


def test_rows_that_are_not_plain_numbers_go_the_slow_way(monkeypatch):
    ragged = [[1, 2, 3, 4], [5, 6], [7, 8, 9, 10]]
    c = _rows_buffer()
    assert c.set_rows("cPointLights", ragged)
    assert bytes(c.m_data) == _packed_one_by_one(monkeypatch, "cPointLights", ragged)


SKIN_LAYOUT = Buffer("cb", 48 * 8 * 2, [Var("cCurrBoneMatrixBuffer", 0, 48 * 8, "float4x3", 8),
                                        Var("cLastBoneMatrixBuffer", 48 * 8, 48 * 8, "float4x3", 8)])  # fmt: skip


def _skin_buffer() -> gs.CConstants:
    return gs.CConstants(SKIN_LAYOUT)  # one layout: the packings are kept per layout


def test_a_skins_bones_are_packed_once_for_a_pose_and_again_when_the_pose_or_the_place_changes(monkeypatch):
    gs.reset_poses()
    calls = []
    original = gs._bone_rows
    monkeypatch.setattr(gs, "_bone_rows", lambda *args: calls.append(1) or original(*args))
    world, pose = np.identity(4), np.stack([np.identity(4)] * 3)
    first = _skin_buffer()
    gs.fill_instance(first, world, pose)
    assert len(calls) == 1
    second = _skin_buffer()
    gs.fill_instance(second, world.copy(), pose.copy())  # the same place and pose in other arrays
    assert len(calls) == 1 and bytes(second.m_data) == bytes(first.m_data)
    other = gs.CConstants(Buffer("cb", 48 * 8 * 2 + 32, [Var("x", 0, 32, "float4"), *[
        Var(v.name, v.offset + 32, v.size, v.type, v.elements) for v in SKIN_LAYOUT.variables]]))  # fmt: skip
    gs.fill_instance(other, world, pose)  # another layout of the frame: the same packing, copied
    assert len(calls) == 1 and bytes(other.m_data[32:]) == bytes(first.m_data)
    moved, posed = world.copy(), pose.copy()
    moved[0, 3] = 2.0
    gs.fill_instance(_skin_buffer(), moved, pose)
    assert len(calls) == 2
    posed[1, 1, 3] = 1.0
    third = _skin_buffer()
    gs.fill_instance(third, world, posed)
    assert len(calls) == 3 and bytes(third.m_data) != bytes(first.m_data)
    for buffer, place, joints in ((first, world, pose), (third, world, posed)):  # the bytes the packing always gave
        reference = _skin_buffer()
        gs._set_bones(reference, place, joints)
        assert bytes(buffer.m_data) == bytes(reference.m_data)


def test_a_cameras_derived_values_are_worked_out_once_for_every_layout_that_fills_from_it(monkeypatch):
    camera = gs.direct_camera((640, 360), (0, 5, 10), (0, 0, 0), 0.8, 0.5, 200)
    inverted = []
    original = np.linalg.inv
    monkeypatch.setattr(np.linalg, "inv", lambda matrix: inverted.append(1) or original(matrix))
    for size in (64, 80):  # two layouts of the frame
        gs._fill_frame(gs.CConstants(Buffer("cb", size, [Var("cRenderBufferSize", 0, 8, "float2")])), camera)
    assert len(inverted) == 2  # the view's and the projection's, once
    assert gs._derived(camera) is gs._derived(camera)
    fov, aspect, ahead, view_proj, projection_inv = gs._derived(camera)
    assert np.allclose(view_proj, camera.view @ camera.projection)
    assert np.allclose(projection_inv, original(camera.projection))
    assert np.allclose(ahead, original(camera.view)[2, :3]) and fov > 0 and aspect > 0


def test_the_lights_travel_and_basis_are_kept_per_sun_and_cannot_be_changed_by_a_caller():
    sun = np.array([0.0, 0.6, 0.8])
    travel = gs.light_travel(sun)
    assert np.allclose(travel, (0.0, -0.6, -0.8)) and gs.light_travel(sun.copy()) is travel
    assert not travel.flags.writeable
    right, up, light = gameshadow.light_basis(sun)
    assert gameshadow.light_basis(sun.copy())[0] is right and light is travel
    assert not right.flags.writeable and not up.flags.writeable
    assert np.isclose(np.linalg.norm(right), 1) and np.isclose(right @ light, 0) and np.isclose(up @ right, 0)
    other = gs.light_travel((1.0, 0.0, 0.0))  # another sun: its own
    assert np.allclose(other, (-1.0, 0.0, 0.0)) and gs.light_travel(sun) is travel


def test_a_forward_frames_light_arrays_are_copied_into_each_buffer_with_the_bytes_written_one_by_one(monkeypatch):
    pytest.importorskip("PySide6")
    from annotoolbox.render import frameforward

    def buffer() -> gs.CConstants:
        return gs.CConstants(Buffer("cb", 560, [Var("cMtxView", 0, 64, "float4x4"), Var("cLgtDirection", 64, 16, "float4"),
                                                Var("cPointLights", 80, 16 * 8, "float4", 8),
                                                Var("cLightClusterBuffer", 208, 16 * 16, "uint2", 16)]))  # fmt: skip

    camera = gs.direct_camera((640, 480), (0, 5, 10), (0, 0, 0), 0.8, 0.5, 200)

    def light(count: int) -> dict:
        return {"cLgtDirection": [0.1, -1.0, 0.2, 0], "cPointLights": [[k, 2, 3, 4] for k in range(count)],
                "cLightClusterBuffer": [[0, count]] * 16}  # fmt: skip

    def one_by_one(frame_light: dict) -> bytes:
        reference = buffer()
        with monkeypatch.context() as patch:
            patch.setattr(gs.CConstants, "_set_plain_rows", lambda *_args: False)
            gs.set_values([reference], frameforward.frame_values(camera, frame_light), frameforward.ROW_ARRAYS)
        return bytes(reference.m_data)

    first_light = light(8)
    for frame_light in (first_light, first_light, light(5), first_light):  # kept, again, changed, changed back
        for _draw in range(3):  # every draw of a frame fills its buffers from the same items
            target = buffer()
            frameforward.fill_frame({"cb": target}, camera, frame_light)
            assert bytes(target.m_data) == one_by_one(frame_light)
