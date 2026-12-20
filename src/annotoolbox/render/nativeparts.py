"""The shipped shaders of the native backend, looked up once for an install and shared by every view that draws with
them (the island view and the viewer's 117 look): the ``CNativeShaders`` of an install, a part's shaders by effect, a
cut-out volume's, and the viewer's switch for the native path.

``shared(files, compiler)`` is the entry (one ``CNativeShaders`` per install and compiler, as ``shaderview.shared``);
``native_shaders(game, compiler, mod)`` is the island view's set of them with its terrain, water and post shaders read;
``found_part`` and ``found_cutout`` find a part's shaders for ``compile_part`` (a loader job). ``is_viewer_wanted``
says whether the viewer draws 117's look through the module. docs/rendering/native-backend.md 11, docs/apps/viewer.md.
"""

from __future__ import annotations

import os
import threading

from ..models.shaders import shadercache, shadernative
from . import nativepartshaders, renderstates

DEPTH_ONLY = renderstates.SPassState(color=False)  # a depth prepass: depth tested and written, no colour
SHADOW = renderstates.GBUFFER_STATE  # a caster's pass into the cascades

# the cut-out volume's effect file and the pixel shader that stands in for its shadow passes' (the game's own flips a
# bit in an array of its own; with the bit in the shadow map's stencil they draw nothing: island-117-view.md)
CUT_OUT_FILE = "model_volume_cutout"
SHADOW_CUT_OUT_PS = (
    "void psCutOutShadowStencil(float4 position : SV_Position) {}\n",
    "psCutOutShadowStencil",
    "ps_6_2",
)

VIEWER_SWITCH = "native_viewer"  # the key in ``Settings.view_switches``: the viewer's 117 look through the module
VIEWER_ENV = "ANNO_NATIVE_VIEWER"  # "0" or "1" overrides the switch (benches)
SHARED = 2  # natives a session keeps (an install's, and a second one's while it switches) [O]
_g_shared: dict[tuple, tuple] = {}
_g_lock = threading.Lock()
_g_viewer = {"switch": False}


def is_viewer_switched_on(settings) -> bool:
    """The settings' switch for the native viewer (``VIEWER_SWITCH`` of ``view_switches``; off unless turned on)."""
    return bool(getattr(settings, "view_switches", {}).get(VIEWER_SWITCH, False))


def set_viewer(is_on: bool) -> None:
    """The switch as the open window's settings hold it: a viewer's renderer reads it when it is made."""
    _g_viewer["switch"] = bool(is_on)


def is_viewer_wanted() -> bool:
    """Whether a viewer made now draws 117's look through the module: ``VIEWER_ENV`` first (``0``/``1``), else the
    switch. Whether it can is the viewer's own check (Direct3D 12, the module loaded, a device that takes it)."""
    forced = os.environ.get(VIEWER_ENV, "")
    if forced in ("0", "1"):
        return forced == "1"
    return _g_viewer["switch"]


def _where(files) -> object:
    """An install's tree known by its folder (a wrapper has ``m_folder`` or ``folder``), else by identity."""
    folder = getattr(files, "m_folder", None) or getattr(files, "folder", None)
    return os.path.normcase(os.path.abspath(folder)) if folder is not None else id(files)


def shared(files, compiler, mod=None, source=None) -> shadernative.CNativeShaders:
    """The session's ``CNativeShaders`` for an install's ``files`` (its tree) and compiler: another view of the same
    install finds what the first read (the shipped cache's names, the reflections, the techniques). ``mod``: the
    island's files with its mod folder, whose precompiled variants count as shipped (a key of its own). ``source``: a
    ``shaderview.CShaderSource`` of the install, whose read shipped cache and graphics set are taken over instead of
    read again."""
    caches = (mod,) if mod is not None and mod is not files else ()
    key = (_where(files), str(getattr(compiler, "m_folder", "")), _where(mod) if caches else None)
    with _g_lock:
        found = _g_shared.get(key)
        if found is None:
            while len(_g_shared) >= SHARED:
                del _g_shared[next(iter(_g_shared))]
            if source is not None:
                natives = shadernative.CNativeShaders(
                    source.m_files, compiler, source.m_game, source.m_graphics, caches
                )
            else:
                natives = shadernative.CNativeShaders(files, compiler, caches=caches)
            found = _g_shared[key] = (natives, files, mod)  # the files kept: an id key stays theirs
        return found[0]


def forget() -> None:
    """Every kept ``CNativeShaders`` let go (tests; a game update changes the build they hold)."""
    with _g_lock:
        _g_shared.clear()


def native_shaders(game, compiler, mod=None):
    """The shipped shaders of the native backend's terrain parts (``render.terrainnative``, ``pagesnative``,
    ``bakenative``) read and reflected, in the ``CNativeShaders`` that keep them; None where none draws natively
    (switched off, no module). A part whose shaders do not read raises again when it is made, which says why.
    ``mod``: the island's files with its mod folder, whose precompiled variants count as shipped."""
    from . import (  # the island view's alone: the viewer imports this module without them
        bakenative,
        copiesnative,
        inlandnative,
        objectsnative,
        oceannative,
        pagesnative,
        postnative,
        shadingnative,
        terrainnative,
        waternative,
    )

    parts = [terrainnative, pagesnative, bakenative, waternative, oceannative, copiesnative, inlandnative, shadingnative,
             postnative]  # fmt: skip
    parts = [candidate for candidate in parts if candidate.is_enabled()]
    if not parts and not objectsnative.is_enabled():  # the objects' shaders are found part by part (``compile_part``)
        return None
    natives = shared(game, compiler, mod)
    for part in parts:
        try:
            part.shaders(natives)
        except Exception:  # that part alone draws the earlier way (``CGameIsland._make``)
            continue
    return natives


def found_part(natives, stem: str, values: dict, transparent=None):
    """A part's shipped shaders (``nativepartshaders.part_shaders``; a transparent part's with its compiled stages,
    ``transparent_shaders``), why not (an exception: the current path draws it) or None when not asked."""
    if natives is None:
        return None
    try:
        if transparent is not None:
            return nativepartshaders.transparent_shaders(natives, stem, values, transparent)
        return nativepartshaders.part_shaders(natives, stem, values)
    except Exception as exc:  # the current path draws it
        return exc


def main_state(state) -> renderstates.SPassState:
    """A part's main pass state: its own technique's in the transparent pass, else the G-buffer's, testing for the
    depth its prepass laid where it has one (the cut-outs). ``state``: the current path's stages or a native part's
    ``SNativeStages``."""
    if state.is_transparent:  # a native part's from its variant's technique (``SNativeStages.state``)
        stage_state = state.state if isinstance(state, nativepartshaders.SNativeStages) else state.pixel_stage.state
        if stage_state is None:
            raise ValueError("a transparent native part carries the states of its technique")
        return renderstates.pass_state(stage_state)
    if state.prepass:  # its stages, or for a native part whether it has one
        return renderstates.SPassState(depth_write=False, depth_equal=True)
    return renderstates.GBUFFER_STATE


def part_states(flags) -> dict:
    """The render states of a native part's roles (``objectsnative.CNativePart``) by ``SNativeStages`` ``flags``."""
    return {"main": main_state(flags), "prepass": DEPTH_ONLY, "shadow": SHADOW}


def found_cutout(natives, source, values: dict):
    """A cut-out volume's shipped shaders (``nativepartshaders.cutout_shaders``, with our shadow pixel shader), why not
    or None, as ``found_part``."""
    if natives is None or os.environ.get(nativepartshaders.CUTOUT_ENV, "") == "0":
        return None
    try:
        own = source.own_stage(*SHADOW_CUT_OUT_PS)
        ps = shadercache.SCachedShader(own.entry, (), own.blob)
        water = values.get("CUT_OUT_WATER", "1") not in ("0", "false", "False")  # as ``cutout_stages`` reads it
        return nativepartshaders.cutout_shaders(natives, CUT_OUT_FILE, values, ps, water)
    except Exception as exc:  # the current path draws it
        return exc
