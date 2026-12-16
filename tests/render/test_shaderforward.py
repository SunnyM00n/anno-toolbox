"""Anno 2205's and 1800's model shaders for the viewer: the engine's sampler blocks as plain sampler states, the options
a material switches on, and a synthetic effect with the engine's macros compiled by FXC (skipped without it). With the
installed game in ``ANNO2205_DIR``: the model pass of the game compiles with the game's own compiler."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from tests.fakes import FakeFiles, require_fxc

from annotoolbox.infra import fxc
from annotoolbox.infra.dxc import SCompiled
from annotoolbox.models.shaders import fxstage
from annotoolbox.render import shaderforward

EFFECT = """
#define DEFINETEXTURE2D(TextureName, MinMagMipFilter, AddressUVW) Texture2D TextureName; \\
    samplerstateblock TextureName##Sampler { Filter = MinMagMipFilter; Address = AddressUVW; MaxAnisotropy = 8; };
#define DEFINETEXTURE2D_CMP(TextureName, F, A) Texture2DCmp TextureName; \\
    samplerstateblock TextureName##Sampler { Filter = F; Address = A; ComparisonFunc = LESS_EQUAL; };
DEFINETEXTURE2D(cModelDiffTex, LINEAR, WRAP);
DEFINETEXTURE2D_CMP(cShadowMap, LINEAR, CLAMP);
cbuffer cbPerFrame { float4x4 cMtxViewProj; };
struct VSIn { float3 Position : S_POSITION(0); float2 TexCoord : S_TEXCOORD(0); };
struct VSOut { float4 Position : S_POSITION(0); float2 TexCoord : S_TEXCOORD(0); };
void vsDefault(in VSIn i, out VSOut o) { o.Position = mul(float4(i.Position, 1), cMtxViewProj); o.TexCoord = i.TexCoord; }
void psDefault(in VSOut i, out float4 c : S_TARGET(0))
{
    c = cModelDiffTex.Sample(cModelDiffTexSampler, i.TexCoord) * cShadowMap.SampleCmpLevelZero(cShadowMapSampler, i.TexCoord, 0.5);
}
technique Default { pass p0 { SetVertexShader(vsDefault()); SetPixelShader(psDefault()); } }
"""


def test_sampler_blocks_become_plain_states_with_their_settings():
    text, states = shaderforward.sampler_blocks(
        "samplerstateblock a { Filter = LINEAR; Address = CLAMP; MaxAnisotropy = 8; };\n"
        "samplerstateblock b : register(s3) { Filter = POINT; ComparisonFunc = LESS_EQUAL; };\n"
        "float f(float2 uv, samplerstateblock s);"
    )
    assert "SamplerState a;" in text and "SamplerComparisonState b;" in text and "SamplerState s)" in text
    assert (states["a"].address_u, states["a"].anisotropy, states["a"].compare) == ("CLAMP", 8, False)
    assert states["b"].compare and states["b"].filter == "MIN_MAG_MIP_POINT"


PLAIN = """
Texture2D cTex;
samplerstateblock cTexSampler { Filter = FILTER; Address = CLAMP; };
struct VSIn { float3 Position : SV_Position; };
struct VSOut { float4 Position : SV_Position; float2 Uv : TEXCOORD0; };
void vsDefault(in VSIn i, out VSOut o) { o.Position = float4(i.Position, 1); o.Uv = i.Position.xy; }
void psDefault(in VSOut i, out float4 c : SV_Target0) { c = cTex.Sample(cTexSampler, i.Uv) * 0.5; }
technique Default { pass p0 { SetVertexShader(vsDefault()); SetPixelShader(psDefault()); } }
"""


class _CountingFxc:
    """A stand-in compiler: its preprocessor drops the directives, a shader's bytecode is its text; compiles counted."""

    def __init__(self) -> None:
        self.compiles = 0

    def version(self) -> str:
        return "stand-in"

    def preprocess(self, text: str, name: str = "") -> tuple[str, str]:
        return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#")), ""

    def compile(self, hlsl: str, entry: str, profile: str, flags: int = 0, name: str = ""):
        self.compiles += 1
        return SCompiled(True, hlsl.encode(), "")

    def reflect(self, blob: bytes) -> None:
        return None


def test_a_change_to_any_rewrite_after_the_preprocessor_compiles_again(monkeypatch):
    """The build cache keys a shader by the text the compiler is handed, so a rewrite that runs after the
    preprocessor (``sm5_raw``, ``slice_targets``, ``structured_as_cbuffers``) needs no version bumped; the sampler
    states are not compiled in and come from the effect itself, never from the cache."""
    fx, compiler = shaderforward.FX_DIR + "plain.fx", _CountingFxc()

    def compile_pass(filter_: str = "LINEAR"):
        files = FakeFiles({fx: PLAIN.replace("FILTER", filter_).encode()})
        return shaderforward.CForwardSource(files, compiler).effect_pass(fx, (), "Default")

    first = compile_pass()
    assert compiler.compiles == 2 and compile_pass()[1].blob == first[1].blob and compiler.compiles == 2
    point = compile_pass("POINT")  # the same text: the cache's shaders, the effect's own sampler state
    assert compiler.compiles == 2 and point[1].samplers["cTexSampler"].filter == "MIN_MAG_MIP_POINT"
    monkeypatch.setattr(shaderforward, "structured_as_cbuffers", lambda hlsl: hlsl.replace("0.5", "0.25"))
    changed = compile_pass()  # only the pixel shader's text changed: it alone compiles again
    assert compiler.compiles == 3 and b"0.25" in changed[1].blob and changed[0].blob == first[0].blob


def test_a_material_switches_on_the_options_its_effect_takes():
    fields = {"NumBonesPerVertex": "3", "NORMAL_ENABLED": "1", "SCAO_ENABLED": "0", "ENVIRONMENT_ENABLED": "1.000000",
              "DIFFUSE_ENABLED": "1"}  # fmt: skip
    got = shaderforward.material_defines(fields, "model_pbr")
    assert got == [("NUM_BONES_PER_VERTEX", "3"), ("NORMAL_ENABLED", ""), ("ENVIRONMENT_ENABLED", "")]
    with pytest.raises(shaderforward.CNoPass):
        shaderforward.CForwardSource(FakeFiles(), None).model_pass({"ShaderID": "99"})


def test_an_effect_with_the_engines_macros_compiles_and_binds_by_name():
    files = FakeFiles({shaderforward.FX_DIR + "t.fx": EFFECT.encode()})
    source = shaderforward.CForwardSource(files, require_fxc(), "anno2205")
    vs, ps = source.effect_pass(shaderforward.FX_DIR + "t.fx", (), "Default")
    assert [(i.semantic, i.location) for i in vs.inputs] == [("SV_Position", 0), ("TEXCOORD0", 1)]
    assert {b.name for b in ps.reflection.bindings} == {"cModelDiffTex", "cModelDiffTexSampler", "cShadowMap",
                                                        "cShadowMapSampler"}  # fmt: skip
    assert ps.samplers["cShadowMapSampler"].compare and not ps.samplers["cModelDiffTexSampler"].compare
    assert ps.types["cShadowMap"] == "Texture2D"


HULL = """
struct VSOut { float4 Position : SV_Position; };
struct Factors { float Edge[4] : SV_TessFactor; float Inside[2] : SV_InsideTessFactor; };
Factors hsPatch(InputPatch<VSOut, 4> input, uint id : SV_PrimitiveID)
{ Factors f; f.Edge[0] = f.Edge[1] = f.Edge[2] = f.Edge[3] = 2; f.Inside[0] = f.Inside[1] = 2; return f; }
[domain("quad")] [partitioning("integer")] [outputtopology("triangle_cw")] [outputcontrolpoints(4)]
[patchconstantfunc("hsPatch")]
VSOut hsTerrain(InputPatch<VSOut, 4> input, uint id : SV_OutputControlPointID) { return input[id]; }
RWStructuredBuffer<float> cOut;
[numthreads(1, 1, 1)] void csFill(uint3 id : SV_DispatchThreadID) { cOut[id.x] = 1.0; }
technique Patches { pass p0 { SetHullShader(hsTerrain()); } };
technique Fill { pass p0 { SetComputeShader(csFill()); } };
"""


def test_one_stage_of_an_effect_compiles_by_its_kind_and_a_bare_declaration_is_dropped():
    """``call_stage`` compiles a compute, hull or domain shader alike (island-1800-2205-view.md 6); the linked source
    declares every function first without its attributes, which FXC's hull profile cannot take."""
    hlsl = 'float4 f ( float a );\nVSOut hsT ( in InputPatch < VSOut , 4 > input );\n[ domain ( "quad" ) ]\nVSOut hsT ( in InputPatch < VSOut , 4 > input )\n{ }\n'
    out = shaderforward.without_declaration(hlsl, "hsT")
    assert out.count("hsT") == 1 and "float4 f ( float a );" in out and '[ domain ( "quad" ) ]' in out
    fx = shaderforward.FX_DIR + "patches.fx"
    source = shaderforward.CForwardSource(FakeFiles({fx: HULL.encode()}), require_fxc(), "anno2205")
    assert source.call_stage(fx, (), "Patches", "hs").entry
    assert {b.name for b in source.call_stage(fx, (), "Fill").reflection.bindings} == {"cOut"}  # a compute shader
    with pytest.raises(shaderforward.CNoPass):
        source.call_stage(fx, (), "Fill", "ds")


@pytest.mark.skipif(not os.environ.get("ANNO2205_DIR"), reason="needs an installed Anno 2205 (ANNO2205_DIR)")
def test_the_installed_games_model_pass_compiles_with_its_own_compiler():
    from annotoolbox.sources import gametree

    folder = Path(os.environ["ANNO2205_DIR"])
    tree = gametree.open_game("anno2205", folder)
    source = shaderforward.CForwardSource(tree, fxc.CFxc.find(folder), "anno2205")
    values = {"ShaderID": "8", "NumBonesPerVertex": "0", "NORMAL_ENABLED": "1"}
    vs, ps = source.model_pass(values)
    assert {"cModelDiffTex", "cModelNormalTex"} <= {b.name for b in ps.reflection.bindings}
    assert {"cModelConstantsMatrix0", "cbPerFrame", "cbModel"} <= {b.name for b in vs.reflection.bindings}


def test_a_dxbc_stage_that_reads_textures_without_a_sampler_gets_a_stand_in_sampler():
    """QRhi's Direct3D 11 backend binds a stage's textures only next to a sampler (2205's vertex shader)."""
    pytest.importorskip("PySide6")
    from types import SimpleNamespace as NS

    from annotoolbox.render.gamedraw import CProgram

    def stage(*bindings):
        refl = NS(bindings=[NS(name=n, kind=k, register=r) for n, k, r in bindings], cbuffers=[])
        return fxstage.SStage(b"DXBC" + bytes(60), "main", refl)

    vs = stage(("cModelConstantsMatrix0", "texture", 0), ("cbModel", "cbuffer", 0))
    ps = stage(("cModelDiffTex", "texture", 0), ("cModelDiffTexSampler", "sampler", 0))
    program = CProgram(vs, ps)
    padded = [k for k in program.m_numbers if k[1] == "sampler" and k[0].startswith("<")]
    assert len(padded) == 1 and program.m_stages[padded[0]].name == "VertexStage"


VERTEX_FETCH = '''
import json
import numpy as np
from PySide6.QtGui import QColor, QRhiDepthStencilClearValue
from PySide6.QtWidgets import QApplication
from annotoolbox.infra import fxc
from annotoolbox.models.shaders import fxstage
from annotoolbox.models.shaders.fxstage import SState
from annotoolbox.render import fxcdraw, gameshader as gs, rhiview
from annotoolbox.render import gameadapt
from annotoolbox.render.gamedraw import CMesh, CProgram
app = QApplication([])
c = fxc.CFxc.find()
VS = """Texture2D<float4> cRows;
struct O { float4 p : SV_Position; float4 c : COLOR0; };
O main(float2 pos : TEXCOORD0) { O o; o.p = float4(pos, 0, 1); o.c = cRows.Load(int3(0, 0, 0)); return o; }"""
PS = "float4 main(float4 p : SV_Position, float4 c : COLOR0) : SV_Target0 { return c; }"
def stage(text, profile, inputs):
    blob = c.compile(text, "main", profile).object
    return fxstage.SStage(blob, "main", c.reflect(blob), inputs, gameadapt.declared_types(text))
vs = stage(VS, "vs_5_0", [gameadapt.SInput("pos", "float2", "SV_Position", 0)])  # read from the position element
ps = stage(PS, "ps_5_0", [])
v = np.array([[-1, -1], [3, -1], [-1, 3]], "<f4")
mesh = CMesh(v.tobytes(), 8, ((0, 7, 2, 0),), np.array([0, 1, 2], np.uint32), 3)

class View(rhiview.CRhiView):
    def draw(self, ctx, screen, size_px):
        draw = fxcdraw.CFxcDraw(ctx, CProgram(vs, ps), mesh, SState(cull="none", depth_test=False), fxcdraw.CDummies(ctx.m_rhi))
        draw.m_fallbacks = {"cRows": (255, 128, 64, 255)}
        def run(cb, batch):
            rt, rp, sig = ctx.render_target(screen, is_cleared=True)
            draw.prepare(rp, (1, sig[2]), batch, {}, lambda c: None)
            cb.beginPass(rt, QColor(0, 0, 255), QRhiDepthStencilClearValue(1.0, 0), batch)
            draw.draw(cb, size_px)
            cb.endPass()
        ctx.native_pass(run)
        self.draw_ref = draw

view = View("d3d11")
img = view.picture(16, 16)
print(json.dumps({"failed": view.m_failed, "pixel": img.pixelColor(8, 8).getRgb()[:3], "error": view.draw_ref.m_error}))
'''


@pytest.mark.slow
@pytest.mark.gpu
def test_a_vertex_shader_reads_its_texture_on_direct_3d_11():
    """The matrix fetch of 2205's vertex shader: without the stand-in sampler the texture reads as zeros."""
    require_fxc()
    from tests.render.renderfakes import render_backends, run_child

    if "d3d11" not in render_backends():
        pytest.skip("no Direct3D 11 device")
    got = run_child(VERTEX_FETCH)
    assert not got["failed"] and not got["error"], got
    r, g, b = got["pixel"]
    assert r > 240 and abs(g - 128) < 8 and abs(b - 64) < 8, got


def test_1800s_bracketed_semantics_and_structured_buffers_are_rewritten_for_fxc():
    text = "float4 n : NORMAL(0); float4 c : SV_Target(1); x = NORMAL(1);"
    got = shaderforward.semantic_calls(text)
    assert ": FX_SEMANTIC_NORMAL(0)" in got and ": FX_SEMANTIC_SV_Target(1)" in got and "x = NORMAL(1)" in got
    prelude = shaderforward.prelude_1800()
    assert "#define FX_SEMANTIC_NORMAL(index) NORMAL##index" in prelude
    assert "#define NORMAL(index)" not in prelude and "SamplerState" not in prelude  # 1800 declares its samplers
    hlsl = "__fx_shared StructuredBuffer < float4x3 > cModelMatrixBuffer : register ( t1 , space3 ) ;\n"
    assert shaderforward.structured_as_cbuffers(hlsl) == (
        "__fx_shared cbuffer cb_cModelMatrixBuffer { float4x3 cModelMatrixBuffer[1024]; };\n"
    )
    _text, states = shaderforward.sampler_blocks(
        "samplerstateblock s : register ( s0 ) { Filter = POINT; Address = CLAMP; ComparisonFunc = NEVER; };"
    )
    assert not states["s"].compare  # 1800 gives every sampler NEVER: only a real test makes a comparison sampler
    assert shaderforward.material_defines({"DIFFUSE_ENABLED": "1"}, "model_pbr", "anno1800")[1:] == [
        ("DIFFUSE_ENABLED", "")
    ]


@pytest.mark.skipif(not os.environ.get("ANNO1800_DIR"), reason="needs an installed Anno 1800 (ANNO1800_DIR)")
def test_the_installed_1800s_model_pass_compiles_with_its_own_compiler():
    from annotoolbox.sources import gametree

    folder = Path(os.environ["ANNO1800_DIR"])
    source = shaderforward.CForwardSource(gametree.open_game("anno1800", folder), fxc.CFxc.find(folder), "anno1800")
    values = {"ShaderID": "8", "NumBonesPerVertex": "0", "NORMAL_ENABLED": "1", "DIFFUSE_ENABLED": "1"}
    vs, ps = source.model_pass(values, shaderforward.TECHNIQUES["anno1800"])
    assert {"cb_cModelMatrixBuffer", "cbModel", "cbCamera"} <= {b.name for b in vs.reflection.bindings}
    assert {"cModelDiffTex", "cModelNormalTex", "cb_cLightClusterBuffer"} <= {b.name for b in ps.reflection.bindings}
    assert "cb_cShadowInformation" in {b.name for b in ps.reflection.bindings}  # the cascades the colour pass reads
    shadow_vs, _ = source.model_pass(values, "ModelObj2Shadow")
    names = {b.name for b in shadow_vs.reflection.bindings}
    assert {"cb_cModelGPUCulledInstanceData", "cb_cShadowInformation"} <= names  # an instance per cascade


def test_1800s_model_water_takes_its_default_technique_and_its_own_switches():
    """shader-compile.md 11 "1800's model water": ShaderID 7 is model_water.fx, drawn by ``Default`` (model_pbr by
    ``ModelDefault``); the flow and detail maps and the engine's small-wave map switch on (shader-compile.md 11
    "1800's small ocean waves")."""
    source = shaderforward.CForwardSource.__new__(shaderforward.CForwardSource)
    source.m_game = "anno1800"
    assert source.color_technique({"ShaderID": "7"}) == "Default"
    assert source.color_technique({"ShaderID": "8"}) == "ModelDefault"
    source.m_game = "anno2205"
    assert source.color_technique({"ShaderID": "7"}) == "Default"
    values = {"FLOW_MAP_ENABLED": "1", "USE_SMALL_WAVE_TEXTURE": "1", "NORMAL_ENABLED": "1"}
    defines = dict(shaderforward.material_defines(values, "model_water", "anno1800"))
    assert "FLOW_MAP_ENABLED" in defines and "NORMAL_ENABLED" in defines and "USE_SMALL_WAVE_TEXTURE" in defines
    assert "model_water" in shaderforward.BLENDED_FILES


@pytest.mark.skipif(not os.environ.get("ANNO1800_DIR"), reason="needs an installed Anno 1800 (ANNO1800_DIR)")
def test_the_installed_1800s_model_water_compiles_and_reads_the_scenes_copies():
    from annotoolbox.sources import gametree

    folder = Path(os.environ["ANNO1800_DIR"])
    source = shaderforward.CForwardSource(gametree.open_game("anno1800", folder), fxc.CFxc.find(folder), "anno1800")
    values = {"ShaderID": "7", "NumBonesPerVertex": "0", "NORMAL_ENABLED": "1", "FLOW_MAP_ENABLED": "1"}
    _vs, ps = source.model_pass(values, source.color_technique(values))
    names = {b.name for b in ps.reflection.bindings}
    assert {"cColorBufferCopy", "cDepthBufferCopy", "cWaterFlowTex"} <= names
    state = source.model_state(values, "Default")  # its second block: premultiplied, the depth written
    assert state.blend and state.depth_write and state.depth_func == "less_equal"


@pytest.mark.skipif(not os.environ.get("ANNO2205_DIR"), reason="needs an installed Anno 2205 (ANNO2205_DIR)")
def test_the_installed_games_glass_is_blended_and_its_model_pbr_casts_a_shadow():
    from annotoolbox.sources import gametree

    folder = Path(os.environ["ANNO2205_DIR"])
    source = shaderforward.CForwardSource(gametree.open_game("anno2205", folder), fxc.CFxc.find(folder), "anno2205")
    pbr = {"ShaderID": "8", "NumBonesPerVertex": "0", "NORMAL_ENABLED": "1"}
    assert source.has_technique(pbr, "Obj2Shadow") and not source.model_state(pbr).blend
    vs, _ps = source.model_pass(pbr, "Obj2Shadow")
    assert "cbShadow" in {b.name for b in vs.reflection.bindings}
    glass = {"ShaderID": "2", "NumBonesPerVertex": "0", "DIFFUSE_ENABLED": "1"}
    state = source.model_state(glass)  # sbModelAlpha, not the planar reflection's sbModelAlphaReflection after it
    assert state.blend and state.dest == "inv_src_alpha" and state.source_alpha == "inv_dst_alpha"
    assert state.cull == "back"


GEOMETRY_EFFECT = EFFECT.replace(
    "technique Default { pass p0 { SetVertexShader(vsDefault()); SetPixelShader(psDefault()); } }",
    """[InputPrimitive(triangle)]
[OutputPrimitive(triangle)]
[MaxOutputVertices(3)]
void gsDefault(VSOut input, out VSOut output)
{
    for (int i = 0; i < 3; ++i) { output.Append(input[i]); }
    output.RestartStrip();
}
renderstateblock sbA { CullMode = NONE; };
renderstateblock sbB { ZWriteEnable = FALSE; };
technique Default
{
    pass p0 { SetStateBlock(sbA); SetVertexShader(vsDefault()); SetGeometryShader(gsDefault());
              SetPixelShader(psDefault()); }
    pass p1 { SetStateBlock(sbB); SetVertexShader(vsDefault()); SetPixelShader(psDefault()); }
}""",
)


def test_a_technique_gives_its_geometry_shader_third_and_its_later_passes_by_number():
    assert shaderforward.pass_of("Default") == ("Default", 0) and shaderforward.pass_of("Default#1") == ("Default", 1)
    files = FakeFiles({shaderforward.FX_DIR + "g.fx": GEOMETRY_EFFECT.encode()})
    source = shaderforward.CForwardSource(files, require_fxc(), "anno2205")
    fx = shaderforward.FX_DIR + "g.fx"
    first = source.effect_pass(fx, (), "Default")
    assert [s.entry for s in first] == ["vsDefault", "psDefault", "gsDefault"]  # no prototype without its count
    assert len(source.effect_pass(fx, (), "Default#1")) == 2
    assert source.technique_state(fx, (), "Default").cull == "none"
    assert not source.technique_state(fx, (), "Default#1").depth_write


def test_the_blended_block_is_the_second_but_the_planar_reflections():
    # 2205's blended effects set four blocks, each followed by its reflection's (front faces); 1800's water two
    blocks = """renderstateblock sbModel { CullMode = BACK; };
renderstateblock sbModelReflection { CullMode = FRONT; };
renderstateblock sbModelAlpha { CullMode = BACK; ZWriteEnable = FALSE; };
renderstateblock sbModelAlphaReflection { CullMode = FRONT; ZWriteEnable = FALSE; };
technique Default
{
    pass p0 { SetStateBlock(sbModel); SetStateBlock(sbModelReflection); SetStateBlock(sbModelAlpha);
              SetStateBlock(sbModelAlphaReflection); SetVertexShader(vsDefault()); SetPixelShader(psDefault()); }
}"""
    text = GEOMETRY_EFFECT[: GEOMETRY_EFFECT.index("renderstateblock")] + blocks
    files = FakeFiles({shaderforward.FX_DIR + "b.fx": text.encode()})
    source = shaderforward.CForwardSource(files, require_fxc(), "anno2205")
    fx = shaderforward.FX_DIR + "b.fx"
    blended = source.technique_state(fx, (), "Default", 1)
    assert blended.cull == "back" and not blended.depth_write
    assert source.technique_state(fx, (), "Default").depth_write


@pytest.mark.skipif(not os.environ.get("ANNO2205_DIR"), reason="needs an installed Anno 2205 (ANNO2205_DIR)")
def test_the_installed_games_interior_mapping_arctic_hair_and_planet_compile():
    from annotoolbox.sources import gametree

    folder = Path(os.environ["ANNO2205_DIR"])
    source = shaderforward.CForwardSource(gametree.open_game("anno2205", folder), fxc.CFxc.find(folder), "anno2205")
    interior = {"ShaderID": "10", "NumBonesPerVertex": "0", "NORMAL_ENABLED": "1", "ENVIRONMENT_ENABLED": "1"}
    assert [s.entry for s in source.model_pass(interior)][2:] == ["gsDefault"]  # its face normals
    arctic = {"ShaderID": "13", "NumBonesPerVertex": "0", "NORMAL_ENABLED": "1"}
    assert len(source.model_pass(arctic)) == 2  # names a geometry shader its text leaves out
    hair = {"ShaderID": "12", "NumBonesPerVertex": "4"}
    assert "cSpecularShiftTex" in {b.name for b in source.model_pass(hair)[1].reflection.bindings}
    planet = {"ShaderID": "16", "NumBonesPerVertex": "0", "ATMOSPHERE_ENABLED": "1", "PLANET_ENABLED": "1",
              "PARALLAX_ENABLED": "1"}  # fmt: skip
    assert source.pass_count(planet) == 2 and source.model_state(planet).blend  # the atmosphere, added first
    assert not source.model_state(planet, "Default#1").blend
    assert ("PARALLAX_ENABLED", "") not in source._material(planet)[1]  # the backdrop's parallax off (ours)
