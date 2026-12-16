"""The game's grade cube of the viewer's 117 look as a texture of the renderer's context (the post chain and the view's
final pass read it): ``grade_lut(renderer)`` reads the file in the background once and keeps the texture."""

from __future__ import annotations

import numpy as np


def grade_lut(renderer):
    """117's ambient names the grade cube: its volume texture, None while it reads or where it failed (kept: not read
    again)."""
    textures = renderer.m_textures
    if "lut" not in textures:
        from ..render import gamelook

        def read():
            return gamelook.read_lut(renderer.m_files.m_files.read(gamelook.lut_path(renderer.m_files.m_files)))

        got = renderer.m_loader.get("lut", read)
        if got is None:
            return None
        if isinstance(got, Exception):
            textures["lut"] = None
            return None
        size = got.shape[0]
        texture = renderer.m_ctx.texture3d((size, size, size), 3, np.ascontiguousarray(got, "f4").tobytes(), dtype="f4")
        texture.repeat_x = texture.repeat_y = texture.repeat_z = False
        textures["lut"] = texture
    return textures["lut"]
