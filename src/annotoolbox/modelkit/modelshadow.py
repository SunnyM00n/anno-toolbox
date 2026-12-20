"""The viewer's own sun shadow map: the depth of the scene from the sun, read by the plain look's draws.

``CModelShadow`` is a mixin of ``modelrender.CModelRenderer``: ``_shadow_pass`` draws the map (kept while the sun,
the groups and their poses stand, ``_shadow_key``), ``_is_shadow_late`` and ``_late_shadow`` make it in the middle of a
frame once the game's passes left a draw that reads it. docs/apps/viewer.md "The renderer".
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..render.camera import gl, look_at, ortho
from .clothplay import flush
from .modelscene import BANNER_SHADER, FOAM_SHADER, WATER_SHADER

SHADOW_SIZE = 2048


class CModelShadow:
    """The shadow map of the model renderer (module docstring)."""

    # the renderer's state and methods these read (``modelrender.CModelRenderer`` sets them)
    m_ctx: Any  # the view's graphics context
    m_box: Any  # the scene's bounds
    m_scene: Any
    m_prog: dict
    m_textures: dict
    _m_shadow: Any  # (depth texture, framebuffer) once made
    _m_shadow_taken: tuple | None
    _m_lazy_maps: bool
    _m_dummy: Any
    _texture: Any
    _texture_key: Any
    _bind_joints: Any
    _uniform_names: Any

    def _is_shadow_late(self, is_plain_ground: bool) -> bool:
        """Whether our shadow map waits for the game's passes: only our look's own draws read it, so in the game's
        look it is made once one is left to draw (none: never), unless our ground is drawn first."""
        return bool(self._m_lazy_maps) and not is_plain_ground

    def _has_decals(self) -> bool:
        return self.m_scene is not None and bool(self.m_scene.m_decals)

    def _late_shadow(self, drawn: list, light_values: dict, target, size_px: tuple[int, int]):
        """The sun's shadow map made in the middle of a frame, the frame's target and state taken up again."""
        shadow = self._shadow_pass(drawn, light_values)
        target.use()
        self.m_ctx.viewport = (0, 0, *size_px)
        self.m_ctx.enable(self.m_ctx.DEPTH_TEST)
        return shadow

    def _shadow_pass(self, drawn: list, light_values: dict):
        ctx = self.m_ctx
        if self._m_shadow is None:
            depth_texture = ctx.depth_texture((SHADOW_SIZE, SHADOW_SIZE))
            depth_texture.compare_func = "<="
            depth_texture.repeat_x = depth_texture.repeat_y = False
            self._m_shadow = (depth_texture, ctx.framebuffer(depth_attachment=depth_texture))
        depth_texture, fbo = self._m_shadow
        min_bounds, max_bounds = self.m_box
        reach = max(float(np.linalg.norm(max_bounds - min_bounds)), 0.5)
        target = (min_bounds + max_bounds) / 2
        sun = np.asarray(light_values["sunDir"], "f4")
        lview = look_at(target + sun * reach * 2, target)
        m = ortho(reach, 0.01, reach * 4) @ lview
        taken = self._shadow_key(drawn, m)
        if taken is not None and taken == self._m_shadow_taken:
            return depth_texture, m  # the same sun, parts and poses: the camera alone moved
        fbo.use()
        ctx.viewport = (0, 0, SHADOW_SIZE, SHADOW_SIZE)
        fbo.clear(depth=1.0)
        ctx.enable(ctx.DEPTH_TEST)
        ctx.disable(ctx.BLEND)
        for part, item, place in drawn:
            material = part.material(item["key"])
            if material.shader in (WATER_SHADER, FOAM_SHADER):
                continue
            prog = self.m_prog[
                "skin_depth"
                if item.get("gpu")
                else "depth_banner"
                if material.shader == BANNER_SHADER
                else "depth_model"
            ]
            self._bind_joints(prog, item)
            prog["viewProj"].write(gl(m))
            if "view" in self._uniform_names(prog):
                prog["view"].write(gl(lview))
            prog["part"].write(gl(place))
            diffuse = self._texture(material.diffuse, True, is_lazy=self._m_lazy_maps)
            if "textured" in self._uniform_names(prog):
                prog["textured"].value = diffuse is not None
            (diffuse or self._m_dummy).use(0)
            flush(item)
            item["vaos"]["depth"].render()
        self._m_shadow_taken = taken
        return depth_texture, m

    def _shadow_key(self, drawn: list, matrix: np.ndarray) -> tuple | None:
        """What the shadow map is a picture of: the sun's matrix, each drawn group with its place, pose and material,
        and how many of their maps are in (a cut-out map arriving changes it); a cloth by the version of its vertices
        (``clothplay`` counts one up whenever it writes them: a cloth that did not step leaves the map as it is)."""
        groups = tuple(
            (
                part.node,
                item["key"],
                place.tobytes(),
                item["pose"],
                item.get("cloth_version", 0) if part.cloth is not None else None,
                part.material(item["key"]).shader,
                part.material(item["key"]).diffuse,
            )
            for part, item, place in drawn
        )
        maps = {part.material(item["key"]).diffuse for part, item, _place in drawn}
        arrived = sum(1 for path in maps if self._texture_key(path, True) in self.m_textures)
        return matrix.tobytes(), arrived, groups
