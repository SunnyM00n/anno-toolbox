"""A pass shader's text rewritten into the binding model QRhi builds, before the game's compiler gets it: registers,
structured buffers, the bindless table and the vertex inputs.

``adapt(hlsl, entry)`` is the entry; ``declared_types`` tells what the reflection does not. The constants the rewrite
sizes its buffers and arrays by are the draw's too. ``gameshader`` fills the inputs. No Qt here. docs/tool-suite.md
section 21, "The game-shader path"; the engine's bindings: docs/rendering/shader-compile.md section 4.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..formats import fxeffect
from . import rawbuffers

# texture arrays the bindless table is spread over: one per size and format of a draw's maps, or one per map file
# (``gamemaps``: an object part names up to 7 files; the switch over them compiles to a branch, not 16 samples)
CLASSES = 16
SLOTS = 256  # bindless indices a draw can use
# a structured buffer becomes a constant buffer of this many elements (64 KB at most), by element type
# (the instance data at 256: four times fewer draws than 64, larger ones were slower on the GPU; island-117-view.md
# "Speed"; a cloth's simulated vertices at 2048, 64 KB: render.clothmesh)
LENGTHS = {"CameraData": 3, "float4x3": 256, "float3x4": 256, "uint": 256, "uint4": 256, "ModelInstanceData": 256,
           "LastModelOrientation": 256, "TerrainBakeSplat": 32, "ClothSimVertex": 2048}  # fmt: skip
DEFAULT_LENGTH = 16
# read-only structured buffers read as raw buffers (``rawbuffers``; every read-write one is): the light clusters
# (32 x 16 x 16 cells) and the point lights, too large for a constant buffer, and the cascades the shadow analysis
# writes on the GPU, the light the sky passes write (gamesky), the eye adaptation's histograms and exposure (eyeadapt),
# the island's coarse heights the terrain's upload reads (terrainpages)
RAW_BUFFERS = (
    "cUploadDataSrc8",
    "cLightClusterBuffer",
    "cPointLights",
    "cShadowInformation",
    "cShadowInfoLastFrame",
    "cLightBuffer",
    "cPerTileHistogramsIn",
    "cMergedHistogramIn",
    "cExposureBuffer",
)
# the model shaders' instance data as the engine feeds it, one buffer a frame for all draws (``adapt(is_frame=True)``:
# raw buffers; the island view, ``gameinstances.CFrameInstances``; island-117-view.md "Speed", part 5)
FRAME_INSTANCES = ("cModelPerFrameDataBuffer", "cModelInstanceDataBuffer", "cCurrBoneMatrixBuffer",
                   "cLastBoneMatrixBuffer", "cModelGPUCulledInstanceData")  # fmt: skip
SYSTEM_INPUTS = ("SV_VertexID", "SV_InstanceID", "SV_PrimitiveID")
# the arrays of textures a shader indexes, read through the bindless stand-in: the engine's table and the terrain
# bake's splat maps (``bindless Texture2D cTrnBakeSplatTextures[96]``; QRhi's Python binding binds no texture arrays)
BINDLESS_TABLES = ("cBindlessTextures", "cTrnBakeSplatTextures")
TEXTURE2D = r"\bTexture2D\b(?!\s*<\s*(?:u?int|bool))(?:\s*<\s*\w+\s*>)?(?!\s*Array|MS)"  # integer ones stay


def _bindless_text() -> str:
    """The stand-in for the engine's ``Texture2D cBindlessTextures[]``: texture arrays per class, a slot table
    (index -> class << 16 | layer), and a structure with the methods the engine's code calls on a texture."""
    arrays = "".join(f"Texture2DArray cBindless{k};\n" for k in range(CLASSES))

    def each(call: str, result: str = "return") -> str:
        cases = "".join(f" case {k}: {result} cBindless{k}.{call};" for k in range(CLASSES))
        return f"switch (Class) {{{cases} }}"

    coordinates = "float3(uv, Layer)"
    methods = [
        f"float4 Sample(SamplerState s, float2 uv) {{ {each(f'Sample(s, {coordinates})')} return 0; }}",
        f"float4 SampleLevel(SamplerState s, float2 uv, float l) {{ {each(f'SampleLevel(s, {coordinates}, l)')} return 0; }}",
        f"float4 SampleBias(SamplerState s, float2 uv, float b) {{ {each(f'SampleBias(s, {coordinates}, b)')} return 0; }}",
        f"float4 SampleGrad(SamplerState s, float2 uv, float2 x, float2 y) {{ {each(f'SampleGrad(s, {coordinates}, x, y)')} "
        "return 0; }",
        *(
            f"float4 Gather{channel}(SamplerState s, float2 uv) {{ {each(f'Gather{channel}(s, {coordinates})')} return 0; }}"
            for channel in ("", "Red", "Green", "Blue", "Alpha")
        ),
        f"float4 Load(int3 p) {{ {each('Load(int4(p.xy, Layer, p.z))')} return 0; }}",
        "float CalculateLevelOfDetailUnclamped(SamplerState s, float2 uv) "
        f"{{ {each('CalculateLevelOfDetailUnclamped(s, uv)')} return 0; }}",
        "float CalculateLevelOfDetail(SamplerState s, float2 uv) "
        f"{{ {each('CalculateLevelOfDetail(s, uv)')} return 0; }}",
        f"void GetDimensions(out uint w, out uint h) {{ uint e; {each('GetDimensions(w, h, e)', '')} }}",
        f"void GetDimensions(out float w, out float h) {{ float e; {each('GetDimensions(w, h, e)', '')} }}",
        "void GetDimensions(uint mip, out uint w, out uint h, out uint n) "
        f"{{ uint e; {each('GetDimensions(mip, w, h, e, n)', '')} }}",
    ]
    return (
        arrays
        + f"cbuffer cb_cBindlessSlots {{ uint4 cBindlessSlots[{SLOTS // 4}]; }};\n"
        + "struct BindlessTex\n{\n    uint Class;\n    uint Layer;\n    "
        + "\n    ".join(methods)
        + "\n};\n"
        + "BindlessTex BindlessAt(uint i) { uint v = cBindlessSlots[i >> 2][i & 3]; "
        "BindlessTex t; t.Class = v >> 16; t.Layer = v & 0xFFFF; return t; }\n"
    )


def _structured(hlsl: str, has_frame_instances: bool = False) -> str:
    """Each ``StructuredBuffer<T>`` as a constant buffer of ``T[n]`` (QRhi binds no structured views), a function
    parameter of that type as the same array; ``RAW_BUFFERS`` and the read-write ones (and with
    ``has_frame_instances`` the instance data, ``FRAME_INSTANCES``) as raw buffers."""

    def length(type_name: str) -> int:
        return LENGTHS.get(type_name, DEFAULT_LENGTH)

    hlsl = rawbuffers.rewrite(hlsl, RAW_BUFFERS + (FRAME_INSTANCES if has_frame_instances else ()))
    # a read-only raw buffer (the planar clouds') read and written alike: QRhi binds storage as unordered access
    hlsl = re.sub(r"(?<!\w)ByteAddressBuffer(\s+\w+\s*;)", r"RWByteAddressBuffer\1", hlsl)

    hlsl = re.sub(
        r"(?m)^\s*StructuredBuffer\s*<\s*(\w+)\s*>\s*(\w+)\s*;",
        lambda match: (
            f"cbuffer cb_{match.group(2)} {{ {match.group(1)} {match.group(2)}[{length(match.group(1))}]; }};"
        ),
        hlsl,
    )
    return re.sub(
        r"\bStructuredBuffer\s*<\s*(\w+)\s*>\s*(\w+)(?=\s*[,)])",
        lambda match: f"{match.group(1)} {match.group(2)}[{length(match.group(1))}]",
        hlsl,
    )


def _bindless(hlsl: str) -> str:
    """The bindless table as ``BindlessTex`` (above): its declaration, its indexing, and a copy of every function
    that takes a ``Texture2D`` taking the stand-in instead (HLSL picks the copy by the argument's type)."""
    for table in BINDLESS_TABLES:
        hlsl = re.sub(rf"(?m)^\s*Texture2D(?:\s*<\s*\w+\s*>)?\s+{table}\s*\[\s*\d*\s*\]\s*;", "", hlsl)
        while (table_start := hlsl.find(table)) >= 0:
            bracket = hlsl.index("[", table_start)
            close = fxeffect.matching(hlsl, bracket)
            hlsl = hlsl[:table_start] + "BindlessAt(" + hlsl[bracket + 1 : close] + ")" + hlsl[close + 1 :]
    hlsl = re.sub(TEXTURE2D + r"(\s+\w+\s*=\s*BindlessAt\()", r"BindlessTex\1", hlsl)
    # a structure's texture member given a table entry (the bake's SplatTextures) holds the stand-in
    for member in set(re.findall(r"\b\w+\.(\w+)\s*=\s*BindlessAt\(", hlsl)):
        hlsl = re.sub(TEXTURE2D + rf"(\s+{member}\s*;)", r"BindlessTex\1", hlsl)
    out, position, made = [], 0, set()
    header = re.compile(r"(?m)^[\w][\w<>, ]*\s+(\w+)\s*\(([^()]*" + TEXTURE2D + r"[^()]*)\)\s*(;|\n\{)")
    for match in header.finditer(hlsl):
        if match.start() < position:
            continue
        end = match.end() if match.group(3) == ";" else fxeffect.matching(hlsl, match.end() - 1, "{}") + 1
        original = hlsl[match.start() : end]
        parameters = re.sub(TEXTURE2D, "BindlessTex", match.group(2))
        copy = original[: match.start(2) - match.start()] + parameters + original[match.end(2) - match.start() :]
        # overloads by the texture's element type (TexelFetch's float .. float4) give one copy: HLSL cannot
        # overload by return type alone
        signature = (match.group(1), re.sub(r"\s+|\b\w+\s*(?=[,)]|$)", "", parameters), match.group(3))
        out += [hlsl[position:end]] + (["\n", copy] if signature not in made else [])
        made.add(signature)
        position = end
    out.append(hlsl[position:])
    return _bindless_text() + "".join(out)


def declared_types(hlsl: str) -> dict[str, str]:
    """The texture and storage-texture declarations of a shader's text, name -> type (``Texture2D<uint>``,
    ``TextureCube``, ``RWTexture2D<float3>``): the reflection does not say a texture's kind or element type."""
    found = re.findall(r"(?m)^\s*((?:RW)?Texture(?:2D|3D|Cube|2DArray)(?:\s*<\s*\w+\s*>)?)\s+(\w+)\s*;", hlsl)
    return {name: re.sub(r"\s+", "", kind) for kind, name in found}


@dataclass(frozen=True)
class SInput:
    """One vertex input of the entry: its member name, HLSL type and the engine's semantic; ``location`` is where
    QRhi feeds it (the Direct3D backends name every attribute ``TEXCOORD<location>``)."""

    name: str
    type: str
    semantic: str
    location: int


@dataclass
class SAdapted:
    """The text ``adapt`` returns and the vertex inputs it found (empty for any shader but a vertex one)."""

    hlsl: str
    inputs: list[SInput] = field(default_factory=list)


def _input_structs(hlsl: str, entry: str) -> list[str]:
    """The structures the entry takes as inputs, in order (2205's cloth reads three vertex streams)."""
    match = re.search(rf"\b{re.escape(entry)}\s*\(", hlsl)
    if not match:
        return []
    parameters = hlsl[match.end() : fxeffect.matching(hlsl, match.end() - 1, "()")]
    found = re.findall(r"(?:^|,)\s*(?:in\s+)?(\w+)\s+\w+", parameters)
    return [
        struct_name
        for struct_name in found
        if struct_name not in ("out", "inout", "uniform") and re.search(rf"\bstruct\s+{struct_name}\s*\{{", hlsl)
    ]


def vertex_inputs(hlsl: str, entry: str) -> tuple[str, list[SInput]]:
    """The text with the entry's input structures under the semantics QRhi feeds (``TEXCOORD<location>``, numbered
    over all of them), and the inputs with the semantics they had."""
    inputs: list[SInput] = []

    def rename(match: re.Match) -> str:
        if match.group(3) in SYSTEM_INPUTS:
            return match.group(0)
        inputs.append(SInput(match.group(2), match.group(1), match.group(3), len(inputs)))
        return f"{match.group(1)} {match.group(2)} : TEXCOORD{len(inputs) - 1}"

    for name in _input_structs(hlsl, entry):
        struct_match = re.search(rf"\bstruct\s+{name}\s*\{{", hlsl)
        if struct_match is None:  # a type the text does not define (a built-in one): nothing to rename
            continue
        close = fxeffect.matching(hlsl, struct_match.end() - 1, "{}")
        body = re.sub(r"\b(\w+)\s+(\w+)\s*:\s*(\w+)", rename, hlsl[struct_match.end() : close])
        hlsl = hlsl[: struct_match.end()] + body + hlsl[close:]
    return hlsl, inputs


def adapt(hlsl: str, entry: str, is_vertex: bool = False, is_frame_instances: bool = False) -> SAdapted:
    """One pass shader's text bound the way QRhi binds: every register in space 0 and placed by the compiler (the
    reflection says where), root constants as constant buffers, structured buffers as constant-buffer arrays (with
    ``is_frame`` the instance data as the frame's raw buffers), the bindless table as texture arrays, unbounded arrays
    sized, and (``is_vertex``) the entry's input structure under the semantics QRhi feeds."""
    hlsl = re.sub(r":\s*register\s*\(\s*[btu]\d+\s*,\s*space\d+\s*\)", "", hlsl)
    hlsl = re.sub(r":\s*register\s*\(\s*b\d+\s*\)", "", hlsl)
    hlsl = _structured(hlsl, is_frame_instances)
    hlsl = _bindless(hlsl)
    hlsl = re.sub(r"(?m)^(\s*\w+(?:<[^>;]*>)?\s+\w+)\s*\[\s*\]\s*;", r"\1[1];", hlsl)
    inputs: list[SInput] = []
    if is_vertex:
        hlsl, inputs = vertex_inputs(hlsl, entry)
    return SAdapted(hlsl, inputs)
