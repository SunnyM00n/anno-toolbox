"""The light of the viewer's own look on the model renderer: the frame's light (``render.light``; in the game's-shaders
look the light its pass hands the view), its uniforms put into a program and the config's lights packed for the plain
shading (``plainshading.light_uniforms``).

``CModelLights`` is a mixin of ``modelrender.CModelRenderer``, which has the ``box`` of the scene, its ``scene``, the
``place`` of a part, the ``game_pass`` and the ``_dummy_shadow`` texture these read.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

from ..render.camera import MIRROR, gl
from ..render.light import light
from . import plainshading

if TYPE_CHECKING:
    from ..render.light2070 import SLook2070
    from .modelscene import CScene
    from .viewstate import SViewState

SHADERS = "shaders"  # the look of the game's own shaders (nativelook.NATIVE)
# [O] night's sun and sky light for what our plain shading draws in the game's-shaders look (unless a pass lights the
# view with its own night), so the lights show; 117's pass is handed it too: its graphs at night are not read yet
NIGHT = 0.06


def under(node: str, roots) -> bool:
    """Whether a part's node lies at or below one of the node paths ``roots``."""
    return any(node == root or node.startswith(root + "/") for root in roots if root is not None)


@dataclass
class _SLook:
    """The fields of the island view's options ``render.light.light`` reads."""

    look2070: bool = False
    underwater: bool = False
    caustics: bool = False
    game_light: bool = False
    scheme: str = "light"
    light2070: SLook2070 | None = None  # None: the copied table (the viewer has no island to select a set by)


class CModelLights:
    """What the renderer needs for the light of a frame (module docstring)."""

    # the renderer's state these read (``modelrender.CModelRenderer`` sets it)
    m_scene: CScene | None
    m_box: tuple[np.ndarray, np.ndarray] | None
    m_game_pass: Any  # the look's pass of the game's shaders (None: our plain look)
    _m_lit: dict
    _m_names: dict
    _m_dummy_shadow: Any  # a depth texture of the device

    def _uniform_names(self, prog):
        """A program's uniform names, for ``in`` (moderngl's own test walks every member; a QRhi device's program
        answers ``in`` itself)."""
        names = self._m_names.get(prog)
        if names is None:
            names = self._m_names[prog] = set(prog) if hasattr(prog, "__iter__") else prog
        return names

    def _light(self, state: SViewState) -> dict:
        """The frame's light: the editor's in our plain look; in the game's-shaders look the game's (a pass that
        finishes as 2070 does takes 2070's), changed by a pass that lights the view itself (``view_light``)."""
        shaders = state.look == SHADERS
        old = shaders and getattr(self.m_game_pass, "m_look2070", False)  # a pass that finishes as 2070
        look = _SLook(look2070=old, game_light=shaders and not old, scheme=state.scheme)
        size = float(np.linalg.norm(self.m_box[1] - self.m_box[0])) if self.m_box is not None else 4.0
        light_values = light(look, max(size, 1.0) * 40)
        light_values["uwTime"] = 0.0
        view_light = getattr(self.m_game_pass, "view_light", None) if shaders else None
        return view_light(light_values, state.night) if view_light is not None else light_values

    def _put_light(self, prog, light_values: dict, eye, shadow) -> None:
        """The frame's light into ``prog``, once a frame for each way (with the shadow or without): every part of
        the frame is lit alike."""
        if self._m_lit.get(prog) == (shadow is None):
            return
        self._m_lit[prog] = shadow is None
        names = self._uniform_names(prog)

        def put(name, value):
            if name in names:
                prog[name].value = value

        for name in ("sunColor", "ambientMode", "fogColor"):
            put(name, light_values[name])
        put("sunDir", tuple(float(component) for component in light_values["sunDir"]))
        for name, default in (("hemiSky", (0, 0, 0)), ("hemiGround", (0, 0, 0)), ("envLight", 0.0),
                              ("flatAmbient", (0, 0, 0)), ("shFactor", 0.0), ("uwLight", (0, 0, 0))):  # fmt: skip
            put(name, light_values.get(name, default))
        if "sh" in light_values and "sh" in names:
            prog["sh"].write(np.asarray(light_values["sh"], "f4").tobytes())
        near, far = light_values.get("fog", (1e5, 2e5))
        put("fogNear", near)
        put("fogFar", far)
        put("eye", tuple(float(component) for component in eye))
        put("uwFx", (0.0, 0.0))
        put("shadowOn", shadow is not None)
        if "shadowMatrix" in names:
            prog["shadowMatrix"].write(gl(shadow[1] if shadow is not None else np.identity(4)))
        if "shadowMap" in names:
            (shadow[0] if shadow is not None else self._m_dummy_shadow).use(7)
            prog["shadowMap"].value = 7

    def _light_set(self, state: SViewState):
        """The config's lights this frame, packed for the plain shading inside the game's-shaders look (none in our
        plain look as a look of its own: the editor's light has none)."""
        if state.look != SHADERS or self.m_scene is None or not self.m_scene.m_lights:
            return (0, b"", b"", b"")
        lights, places = [], []
        for lamp in self.m_scene.m_lights:
            place = self.place(lamp, state)
            if place is not None and state.shows(lamp):
                lights.append(lamp)
                places.append(MIRROR @ place)
        middle = (self.m_box[0] + self.m_box[1]) / 2 if self.m_box is not None else np.zeros(3)
        return plainshading.light_uniforms(lights, places, state.light_color, middle)
