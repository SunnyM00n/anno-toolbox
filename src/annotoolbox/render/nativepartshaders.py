"""Which of the game's shipped shaders an object part draws with natively: its variant by effect, vertex format and
material switches, and per role (G-buffer or transparent, prepass, shadow, a cut-out's passes) the technique's two.

``part_shaders`` is the entry (``cutout_shaders``, ``transparent_shaders``), run in the background; ``objectsnative``
draws with what it finds. docs/rendering/native-backend.md sections 11 and 12.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

FALLBACK_ENV = "ANNO_NATIVE_OBJECTS_COMPILE"  # "0": a variant the game does not ship stays on the current path
CUTOUT_ENV = "ANNO_NATIVE_CUTOUTS"  # "0": the cut-out volumes by the current path (their stencil passes)
WATER_ENV = "ANNO_NATIVE_WATER"  # "0": the transparent parts by the current path too (``waternative.ENV``)
# a part's roles (``desktopgameobjects._CPart``'s passes) -> the technique kind the engine names (shaderview.TECHNIQUES)
ROLES = {"main": "gbuffer", "prepass": "prepass", "shadow": "shadow"}
# the techniques a part draws with (``shaderview.TECHNIQUES``' G-buffer, shadow and prepass, the cut-out's own): a
# variant the game does not ship is compiled with these alone (``NativeShaders.fallback``)
ONLY = r"Deferred$|(?:Obj2|Cloth|CutOut)Shadow$|DepthPrepass$|^CutOut$"
TRANSPARENT = ONLY + r"|Transparent$"  # a transparent part's variant: its main pass among them
MATERIAL_SPACE = 2  # the register space of the material structures


class CNativeError(RuntimeError):
    """A part the native objects do not draw (said in its reason; it draws by the current path)."""


@dataclass
class SPartShaders:
    """A part's native shaders: its variant, per role the vertex and pixel shader (``shadercache.SCachedShader``)
    and their reflections; ``flags`` what the part's owner takes instead of the current path's stages."""

    variant: object
    stages: dict
    reflections: dict
    is_transparent: bool = False  # its main pass draws in the transparent pass (step 6: ``waternative``)
    flags: object = None  # SNativeStages: found with no compile of the current path

    def structured(self) -> list:
        """The material structures every role reads (space 2), once each by name."""
        out = {}
        for reflection in (pair_reflection for pair in self.reflections.values() for pair_reflection in pair):
            names = {
                binding.name
                for binding in reflection.bindings
                if binding.space == MATERIAL_SPACE and binding.kind == "structured"
            }
            out.update({cbuffer.name: cbuffer for cbuffer in reflection.cbuffers if cbuffer.name in names})
        return list(out.values())


@dataclass
class SNativeStages:
    """What a part drawn natively takes from its techniques instead of the current path's compile
    (``shaderview.SDrawStages``' flags): the material references, whether it has a prepass; ``water``: a cut-out
    volume's ``CUT_OUT_WATER`` (None: not a cut-out); ``transparent``: its main pass draws in the transparent pass,
    by ``state``, its technique's render states for its own variant."""

    refs: tuple
    prepass: bool
    shadow: bool
    water: bool | None = None
    is_transparent: bool = False
    state: dict | None = None


def part_variant(natives, stem: str, values: dict):
    """A part's variant by its effect, vertex format and material switches (``CNativeError`` without one, or for a
    variant not shipped while ``FALLBACK_ENV`` is 0)."""
    from ..models.shaders import shadercache

    effect_info = natives.m_game.read_info(stem)
    if effect_info is None:
        raise CNativeError(f"no effect {stem}")
    vertex_format = values.get("VertexFormat", "")
    if not vertex_format:
        raise CNativeError("the material names no vertex format")
    variant = natives.variant(
        stem, vertex_format, shadercache.material_switches(effect_info.references, natives.m_game.m_materials, values)
    )
    if os.environ.get(FALLBACK_ENV, "") == "0" and not natives.shipped(variant):
        raise CNativeError(f"{stem}: the variant is not shipped")
    return variant, effect_info.references


def role_calls(natives, variant, is_transparent: bool = False) -> tuple[dict[str, tuple], dict]:
    """(per role the vertex and pixel shader's (function, literal arguments) of the first technique the role's
    pattern names (``shaderview.TECHNIQUES``) whose first pass's shaders the variant holds, as the current path
    picks it from the variant's own text; the main technique's render states). The prepass only for a main pass that
    tests its depth for equality. ``is_transparent``: the main pass is the transparent technique, read from the
    variant's own techniques (its switches change its states). ``CNativeError`` without a main technique."""
    from . import shaderview

    held = {
        (shader.name, "".join(shader.arguments).replace(" ", ""))
        for shader in natives.shaders(variant, TRANSPARENT if is_transparent else ONLY).values()
    }
    techniques = list(natives.techniques(variant.stem, variant if is_transparent else None).values())

    def first(kind: str):
        for technique in techniques:
            pair = [next((call for call in technique.calls if call[0] == stage), None) for stage in ("vs", "ps")]
            names = [(call[1], call[2]) for call in pair if call]
            if (
                shaderview.TECHNIQUES[kind].search(technique.name)
                and len(names) == len(pair)
                and all(name in held for name in names)
            ):
                return technique, tuple(names)
        return None, None

    main, calls = first("transparent" if is_transparent else ROLES["main"])
    if main is None:
        raise CNativeError(
            "no transparent technique" if is_transparent else "no G-buffer technique: a transparent part"
        )
    equal = main.state.get("zfunc", "").upper() == "EQUAL"
    found = {
        "main": calls,
        "shadow": first(ROLES["shadow"])[1],
        "prepass": first(ROLES["prepass"])[1] if equal else None,
    }
    return {role: calls for role, calls in found.items() if calls is not None}, main.state


def cutout_shaders(natives, stem: str, values: dict, own_ps, is_water: bool) -> SPartShaders:
    """In the background: a cut-out volume's shipped shaders by role, its technique ``CutOut``'s two passes (``main``
    counts into the stencil, ``clear`` sets the far depth; the second only where the variant has it) and
    ``CutOutShadow``'s vertex shaders with ``own_ps`` (ours, a ``shadercache.SCachedShader``: the engine's flip a
    texel's bit in an array of its own) as ``shadow_mark`` and ``shadow_clear``, both only with ``clear``;
    ``is_water``: whether it cuts the water (its stencil bits)."""
    variant, refs = part_variant(natives, stem, values)
    held = {
        (shader.name, "".join(shader.arguments).replace(" ", "")) for shader in natives.shaders(variant, ONLY).values()
    }
    techniques = natives.techniques(stem)

    def passes(name: str) -> list:
        calls = [call for call in techniques[name].calls if (call[1], call[2]) in held] if name in techniques else []
        return [
            calls[k : k + 2]
            for k in range(0, len(calls) - 1, 2)
            if [call[0] for call in calls[k : k + 2]] == ["vs", "ps"]
        ]

    def shaders(pair) -> dict:
        return {stage: natives.call(variant, function, args, ONLY) for stage, function, args in pair}

    cut, cast = passes("CutOut"), passes("CutOutShadow")
    if not cut:
        raise CNativeError(f"{stem}: no CutOut pass")
    found = {"main": shaders(cut[0])}
    if len(cut) > 1:
        found["clear"] = shaders(cut[1])
        if len(cast) > 1:
            found.update({role: {"vs": shaders(pair)["vs"], "ps": own_ps}
                          for role, pair in zip(("shadow_mark", "shadow_clear"), cast, strict=False)})  # fmt: skip
    reflected = {
        role: (natives.reflection(shader["vs"]), natives.reflection(shader["ps"])) for role, shader in found.items()
    }
    return SPartShaders(
        variant, found, reflected, flags=SNativeStages(tuple(refs), False, "shadow_mark" in found, is_water)
    )


def part_shaders(natives, stem: str, values: dict) -> SPartShaders:
    """In the background: the shipped shaders of a part's passes (``role_calls``), found by the variant's name, with
    no compile of the current path; a variant the game does not ship is compiled from the unmodified source
    (``NativeShaders.fallback``) unless ``FALLBACK_ENV`` is 0. ``SPartShaders.stages`` holds them by role."""
    variant, refs = part_variant(natives, stem, values)
    try:
        roles, state = role_calls(natives, variant)
        is_transparent = False
    except CNativeError:  # no G-buffer technique: its main pass in the transparent pass (step 6), by its own states
        if os.environ.get(WATER_ENV, "") == "0":
            raise CNativeError(
                f"a transparent part: the transparent pass is drawn the earlier way ({WATER_ENV}=0)"
            ) from None
        roles, state = role_calls(natives, variant, is_transparent=True)
        is_transparent = True
    only = TRANSPARENT if is_transparent else ONLY
    found, reflected = {}, {}
    for role, calls in roles.items():
        shaders = tuple(natives.call(variant, function, args, only) for function, args in calls)
        found[role] = dict(zip(("vs", "ps"), shaders, strict=True))
        reflected[role] = tuple(natives.reflection(shader) for shader in shaders)
    flags = SNativeStages(tuple(refs), "prepass" in found, "shadow" in found, is_transparent=is_transparent,
                         state=state if is_transparent else None)  # fmt: skip
    return SPartShaders(variant, found, reflected, is_transparent=is_transparent, flags=flags)


def transparent_shaders(natives, stem: str, values: dict, stages) -> SPartShaders:
    """In the background: a transparent part's shipped shaders (its main pass in the transparent pass, step 6),
    following the current path's compile (``stages``: ``shaderview.SDrawStages``; its technique's render states are
    the variant's own, which the effect's techniques alone do not give), found by their entries."""
    from . import shaderview

    if os.environ.get(WATER_ENV, "") == "0":
        raise CNativeError(f"a transparent part: the transparent pass is drawn the earlier way ({WATER_ENV}=0)")
    variant, _refs = part_variant(natives, stem, values)
    roles = {"main": (stages.vertex_stage, stages.pixel_stage), "prepass": stages.prepass, "shadow": stages.shadow}
    found, reflected = {}, {}
    for role, pair in roles.items():
        if pair is None:
            continue
        kind = "transparent" if role == "main" else ROLES[role]
        shaders = tuple(natives.entry(variant, stage.entry, shaderview.TECHNIQUES[kind]) for stage in pair)
        found[role] = dict(zip(("vs", "ps"), shaders, strict=True))
        reflected[role] = tuple(natives.reflection(stage) for stage in shaders)
    return SPartShaders(variant, found, reflected, is_transparent=True)
