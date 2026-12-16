"""Anno 2070's shaders for the viewer: the Direct3D 10 / 11 effect dialect split (techniques, shader objects, states),
the sampler and render states read from the text, the material's defines and effect, a synthetic effect compiled by the
compiler the game used (``d3dcompiler_43``, skipped without it) and drawn on QRhi's Direct3D 11 backend by name (in a
child process, skipped without a device). With the installed game in ``ANNO2070_DIR``: a real model material."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from tests.fakes import FakeFiles, require_fxc
from tests.models.modelfakes import SHADER_EFFECT as EFFECT

from annotoolbox.formats import fx11effect
from annotoolbox.models.cfg import cfg2070
from annotoolbox.models.shaders import fxstage, shader2070


def test_the_effect_dialect_is_split_into_techniques_objects_and_text():
    found = fx11effect.split(EFFECT)
    tech = found.technique("Deferred")
    assert tech is not None and tech.format == "P3T2"
    p = tech.passes[0]
    assert (p.rasterizer, p.depth, p.blend) == ("rs", "ds", "bs")
    vs, ps = p.call("vs"), p.call("ps")
    assert (vs.function, vs.args, vs.profile) == ("vs_T", ("1", "0"), "vs_5_0")
    assert (ps.function, ps.args, p.call("gs")) == ("ps_T", (), None)
    assert "technique11" not in found.hlsl and "vertexshader" not in found.hlsl
    assert "shared" not in found.hlsl and "#line 9" not in found.hlsl  # the directive inside the parameter list
    assert found.hlsl.count("\n") == EFFECT.count("\n") - 1  # the removed #line 9 took its line, the rest kept theirs
    with pytest.raises(fx11effect.CFx11Error):
        fx11effect.split("technique11 T { pass p { SetPixelShader(Odd(1)); } }")


def test_sampler_and_render_states_are_read_from_the_text():
    found = fx11effect.split(EFFECT)
    s = fxstage.samplers_of(found.hlsl)["sTexture0"]
    assert (s.filter, s.address_u, s.anisotropy, s.compare) == ("ANISOTROPIC", "CLAMP", 16, False)
    assert "{" not in fxstage.plain_samplers(found.hlsl).split("sTexture0")[1].split(";")[0]
    p = found.technique("Deferred").passes[0]
    state = fxstage.pass_state(fxstage.read_states(found.hlsl), p.rasterizer, p.depth, p.blend)
    assert (state.cull, state.depth_test, state.depth_write, state.blend) == ("none", False, False, True)
    assert (state.source, state.dest) == ("src_alpha", "inv_src_alpha")
    assert fxstage.pass_state({}, "", "", "") == fxstage.SState()  # no block: the defaults of the effect compiler


def _material(index=0, flags=("diffuse", "normal"), bones=1) -> cfg2070.SMaterial:
    textures = {"diffuse": "a.png", "environment": "e.dds"}
    return cfg2070.SMaterial(
        "m", index, "P4h_N4b_G4b_B4b_T2h_I4b", textures, dict.fromkeys(flags, True), {}, bones=bones
    )


def test_a_material_gives_its_effect_and_defines_as_the_engine_does():
    values = dict(shader2070.material_values(_material(), lambda name: "data/maps/" + name))
    assert values["Texture.diffuse"] == "data/maps/a.png" and values["Texture.normal"] == ""
    assert shader2070.model_effect(values).endswith("model_glow.fx")
    defines = dict(shader2070.material_defines(values))
    assert defines["DIFFUSE_ENABLED"] == defines["NORMAL_ENABLED"] == "1" and "ENVIRONMENT_ENABLED" not in defines
    assert defines["NUM_BONES_PER_VERTEX"] == "1" and defines["VERTEX_FORMAT"] == '"P4h_N4b_G4b_B4b_T2h_I4b"'
    assert defines["P4H_N4B_G4B_B4B_T2H_I4B"] == "1"
    water = dict(shader2070.material_values(_material(1, ("diffuse", "environment", "normal")), str))
    assert "NORMAL_ENABLED" not in dict(shader2070.material_defines(water))  # the water shader takes environment only
    assert "ENVIRONMENT_ENABLED" in dict(shader2070.material_defines(water))
    with pytest.raises(shader2070.CNoPass):
        shader2070.model_effect({"Owner": "CLOTH", "ShaderIndex": 0})
    with pytest.raises(shader2070.CNoPass):
        shader2070.model_effect({"Owner": "MODEL", "ShaderIndex": 99})


def test_117s_samplers_come_from_the_words_in_their_names():
    point = fxstage.sampler_named("PointClampSampler")
    assert (point.filter, point.address_u, point.compare) == ("MIN_MAG_POINT_MIP_LINEAR", "CLAMP", False)
    assert fxstage.sampler_named("LinearWrap") == fxstage.SSampler(
        "MIN_MAG_MIP_LINEAR", "WRAP", "WRAP", "WRAP", 1, False
    )
    assert fxstage.sampler_named("ShadowCmpClamp").compare


def _source(compiler) -> shader2070.CSource2070:
    files = FakeFiles({shader2070.FX_DIR + "test.fx": EFFECT.encode()})
    return shader2070.CSource2070(files, compiler)


def test_a_pass_compiles_with_its_arguments_defaults_and_vertex_inputs():
    source = _source(require_fxc("d3dcompiler_43"))
    got = source.effect_pass(shader2070.FX_DIR + "test.fx", (), "Deferred")
    assert got.state.cull == "none" and not got.state.depth_test
    r = got.vertex_stage.reflection
    assert r.bindings == []  # the vertex shader reads no buffer and no map
    assert [s for s, _i, _r in r.inputs] == ["TEXCOORD", "TEXCOORD"]  # the semantics QRhi feeds
    assert [(i.semantic, i.location) for i in got.vertex_stage.inputs] == [("SV_Position", 0), ("TEXCOORD0", 1)]
    assert {b.name for b in got.pixel_stage.reflection.bindings} == {"cbMeshConstants", "cTexture0", "sTexture0"}
    assert (
        got.pixel_stage.samplers["sTexture0"].address_u == "CLAMP" and got.pixel_stage.types["cTexture0"] == "Texture2D"
    )
    again = source.effect_pass(shader2070.FX_DIR + "test.fx", (), "Deferred")
    assert again.vertex_stage.blob == got.vertex_stage.blob  # from the build cache the second time
    with pytest.raises(shader2070.CNoPass):
        source.effect_pass(shader2070.FX_DIR + "test.fx", (), "Nowhere")


DRAW = """
import json
import numpy as np
from PySide6.QtGui import QColor, QRhiDepthStencilClearValue
from PySide6.QtWidgets import QApplication
from annotoolbox.infra import fxc
from annotoolbox.models.shaders import shader2070
from annotoolbox.render import fxcdraw, rhiview
from annotoolbox.render.gamedraw import CMesh, CProgram
from tests.fakes import FakeFiles
from tests.models.modelfakes import SHADER_EFFECT as EFFECT
app = QApplication([])
source = shader2070.CSource2070(FakeFiles({shader2070.FX_DIR + "test.fx": EFFECT.encode()}),
                               fxc.CFxc.find(library="d3dcompiler_43"))
stages = source.effect_pass(shader2070.FX_DIR + "test.fx", (), "Deferred")
v = np.array([[-1, -1, 0, 0, 1], [3, -1, 0, 2, 1], [-1, 3, 0, 0, -1]], "<f4")
mesh = CMesh(v.tobytes(), 20, ((0, 7, 3, 0), (4, 7, 2, 12)), np.array([0, 1, 2], np.uint32), 3)

class View(rhiview.CRhiView):
    def draw(self, ctx, screen, size_px):
        dummies = fxcdraw.CDummies(ctx.m_rhi)
        draw = fxcdraw.CFxcDraw(ctx, CProgram(stages.vertex_stage, stages.pixel_stage), mesh, stages.state, dummies)
        draw.m_fallbacks = {"cTexture0": (255, 128, 64, 255)}  # no texture given: the stand-in colour, found by name
        def run(cb, batch):
            rt, rp, sig = ctx.render_target(screen, is_cleared=True)
            draw.prepare(rp, (1, sig[2]), batch, {}, lambda c: c["cbMeshConstants"].set_rows("cMtxMeshWorld", [[1, 0.5, 1, 1]]))
            cb.beginPass(rt, QColor(0, 0, 255), QRhiDepthStencilClearValue(1.0, 0), batch)
            draw.draw(cb, size_px)
            cb.endPass()
        ctx.native_pass(run)
        self.draw_ref = draw

view = View("d3d11")
img = view.picture(16, 16)
print(json.dumps({"failed": view.m_failed, "pixel": img.pixelColor(8, 8).getRgb()[:3], "error": view.draw_ref.m_error}))
"""


@pytest.mark.slow
def test_a_pass_draws_on_direct_3d_11_with_its_textures_and_constants_found_by_name():
    require_fxc("d3dcompiler_43")
    from tests.render.renderfakes import render_backends, run_child

    if "d3d11" not in render_backends():
        pytest.skip("no Direct3D 11 device")
    got = run_child(DRAW)
    assert not got["failed"] and not got["error"], got
    r, g, b = got["pixel"]
    assert r > 240 and abs(g - 64) < 8 and abs(b - 64) < 8, got  # the stand-in colour times the constant row


@pytest.mark.skipif(not os.environ.get("ANNO2070_DIR"), reason="needs an installed Anno 2070 (ANNO2070_DIR)")
def test_the_installed_games_model_shader_compiles_and_binds_its_maps_by_name():
    from annotoolbox.sources import gametree

    tree = gametree.open_game("anno2070", Path(os.environ["ANNO2070_DIR"]))
    source = shader2070.CSource2070(tree, require_fxc("d3dcompiler_43"))
    values = {"Owner": "MODEL", "ShaderIndex": 0, "VertexFormat": "P4h_N4b_G4b_B4b_T2h", "Switch.diffuse": 1,
              "Switch.normal": 1, "Bones": 0}  # fmt: skip
    got = source.model_pass(values)
    names = {b.name for b in got.pixel_stage.reflection.bindings}
    assert {"cTexture0", "cTexture1", "sTexture0", "sTexture1"} <= names
    assert {c.name for c in got.vertex_stage.reflection.cbuffers} >= {"cbMeshConstants", "cbMtxProj"}
    assert [s for s, _i, _r in got.pixel_stage.reflection.outputs] == ["SV_Target"] * 3  # the three G-buffer targets
    light = source.effect_pass("data/system/shaders/fx/deferredshading.fx", (), "DeferredShadingNoShadow")
    assert {"cTexture0", "cTexture1", "cTexture2", "cTexture3"} <= {
        b.name for b in light.pixel_stage.reflection.bindings
    }


def test_an_objects_rows_carry_its_color_damage_and_matrices():
    """The dye shader reads the player's colour from the first row (``frame2070.object_rows``)."""
    pytest.importorskip("PySide6")
    import numpy as np

    from annotoolbox.render import frame2070

    rows, per_object = frame2070.object_rows(np.identity(4), None, 0, (0.1, 0.2, 0.3))
    assert rows[0] == [0.1, 0.2, 0.3, 1.0] and rows[1] == [0.0] * 4 and per_object == 6
    assert frame2070.object_rows(np.identity(4), None)[0][0] == [1.0, 1.0, 1.0, 1.0]  # white without a colour
