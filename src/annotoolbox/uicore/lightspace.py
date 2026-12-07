"""The UI's colour as the game's shader keeps it: pictures and tints in linear light, blended premultiplied in floating
point, the UI target laid over the scene and turned back to display values.

``straight_linear(rgba)`` reads a picture, ``tint(rgb)`` a vertex colour, ``compose(ui, scene)`` lays the UI target
over the scene and ``display(linear)`` gives 8-bit display values. The rules are docs/rendering/ui-117.md section 2;
the reference backend (docs/ui/phoenix-engine.md section 3.2) draws through them.
"""

from __future__ import annotations

import numpy as np

from ..models.textures.mipchain import linear_to_srgb8, srgb_to_linear

CLEAR = (0.0, 0.0, 0.0, 0.0)  # the UI target's clear colour [I]: not read, assumed transparent black (ui-117.md)


def straight_linear(rgba: np.ndarray) -> np.ndarray:
    """An 8-bit straight-alpha picture ``(h, w, 4)`` in linear light: float32, the alpha left as it is stored."""
    out = np.empty(rgba.shape, np.float32)
    out[..., :3] = srgb_to_linear(rgba[..., :3])
    out[..., 3] = rgba[..., 3] / 255.0
    return out


def premultiplied(straight: np.ndarray) -> np.ndarray:
    """Straight float rgba as premultiplied rgba (a copy)."""
    out = straight.astype(np.float32, copy=True)
    out[..., :3] *= out[..., 3:4]
    return out


def tint(rgb: tuple[int, int, int]) -> np.ndarray:
    """A vertex colour (``ColorTint``, a text colour) in display values turned to linear light, float32 (3,)."""
    return srgb_to_linear(np.clip(np.asarray(rgb[:3], np.int64), 0, 255)).astype(np.float32)


def compose(ui: np.ndarray, scene: np.ndarray | None = None) -> np.ndarray:
    """The composite pass: ``ui.rgb x ui.a + scene x (1 - ui.a)`` with the premultiplied UI target ``(h, w, 4)`` over
    the linear ``scene`` ``(h, w, 3)`` (black where None); a half-transparent pixel so takes its alpha twice
    (ui-117.md section 2, *inferred*)."""
    alpha = np.clip(ui[..., 3:4], 0.0, 1.0)
    below = np.zeros(ui.shape[:2] + (3,), np.float32) if scene is None else scene.astype(np.float32)
    return ui[..., :3] * alpha + below * (1.0 - alpha)


def display(linear: np.ndarray) -> np.ndarray:
    """Linear light ``(h, w, 3)`` as 8-bit display values (the sRGB curve, clipped at 1)."""
    return linear_to_srgb8(linear)
