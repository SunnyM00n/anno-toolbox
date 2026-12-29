"""The interactive drawing backend on the GPU: the batches ``uicore.gpubatch`` records from a frame, drawn by the
game's UI shader rule into a 16-bit float target in linear light, and laid over the scene as the game's composite
does (docs/rendering/ui-117.md sections 2 and 3; docs/ui/phoenix-engine.md section 3.2).

``CGpuCanvas(ctx)`` draws on an OpenGL context of the moderngl kind; ``render(frame, pictures, size_px, drawing)`` is the UI
target as floats, ``composite`` lays it over a scene, ``measure`` and ``is_within`` hold it against the reference
backend. Pictures go up as the reference reads them, and a text is drawn by the reference into a picture of its own.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from PySide6.QtGui import QColor, QImage, QPainter, QTransform

from ..models.textures import mipchain
from ..uicore import gpubatch, lightspace, uvmap
from ..uicore.drawlist import EBlend, SFrame
from ..uicore.gpubatch import SBatch
from ..uicore.interfaces import IPictureSource, SDrawing
from ..uicore.matrices import IDENTITY, bounds
from ..uicore.picturedecode import SPicture
from ..uicore.worldscene import CScene
from . import canvas, linearcanvas

MAX_SOFT = gpubatch.MAX_CLIPS  # soft masks a batch samples: as many as the game's draw call holds masks
# [I] The GPU's tolerance against the reference backend: the share of a picture's pixels within WITHIN of 255 in every
# channel. Set from the measure over 117's scenes (docs/ui/phoenix-engine.md section 5, "The Toolbox on the engine").
WITHIN, MIN_SHARE = 4, 0.98
VERTEX = """
#version 330
uniform vec2 u_size;
in vec2 in_pos; in vec2 in_uv; in vec4 in_colour;
out vec2 v_ref; out vec2 v_uv; out vec4 v_colour;
void main() {
    v_ref = in_pos; v_uv = in_uv; v_colour = in_colour;
    gl_Position = vec4(in_pos.x / u_size.x * 2.0 - 1.0, 1.0 - in_pos.y / u_size.y * 2.0, 0.0, 1.0);
}
"""
FRAGMENT = """
#version 330
uniform sampler2D u_picture; uniform bool u_textured; uniform int u_address;
uniform int u_clip_count;
uniform vec4 u_clip_matrix[8]; uniform vec4 u_clip_place[8]; uniform vec4 u_clip_soft[8]; uniform int u_clip_mask[8];
uniform int u_clip_union[8]; uniform vec4 u_clip_uv[8]; uniform vec4 u_clip_uv_at[8];
uniform sampler2D u_mask0; uniform sampler2D u_mask1; uniform sampler2D u_mask2; uniform sampler2D u_mask3;
uniform sampler2D u_mask4; uniform sampler2D u_mask5; uniform sampler2D u_mask6; uniform sampler2D u_mask7;
in vec2 v_ref; in vec2 v_uv; in vec4 v_colour;
out vec4 f_colour;
float mask_alpha(int k, vec2 uv) {
    if (k == 0) return texture(u_mask0, uv).a;
    if (k == 1) return texture(u_mask1, uv).a;
    if (k == 2) return texture(u_mask2, uv).a;
    if (k == 3) return texture(u_mask3, uv).a;
    if (k == 4) return texture(u_mask4, uv).a;
    if (k == 5) return texture(u_mask5, uv).a;
    if (k == 6) return texture(u_mask6, uv).a;
    return texture(u_mask7, uv).a;
}
bool outside(vec2 t) { return t.x < 0.0 || t.x > 1.0 || t.y < 0.0 || t.y > 1.0; }
float mask_at(int i, vec2 p) {  // a mask picture's alpha at the place p (0..1) of its box, by its address mode
    vec4 m = u_clip_uv[i]; vec4 at = u_clip_uv_at[i];
    vec2 t = vec2(m.x * p.x + m.z * p.y + at.x, m.y * p.x + m.w * p.y + at.y);
    int mode = int(at.z + 0.5);
    if (mode == 0 && outside(t)) return 0.0;
    t = mode == 2 ? vec2(outside(t) ? fract(t.x) : t.x, outside(t) ? fract(t.y) : t.y) : clamp(t, 0.0, 1.0);
    return mask_alpha(u_clip_mask[i], t);
}
void main() {
    vec4 colour = v_colour;
    if (u_textured) colour *= (u_address == 0 && outside(v_uv)) ? vec4(0.0) : texture(u_picture, v_uv);
    float joined = 0.0;  // the coverage of a run of pieces that add up
    for (int i = 0; i < u_clip_count; i++) {
        vec4 m = u_clip_matrix[i]; vec4 p = u_clip_place[i];
        vec2 local = vec2(m.x * v_ref.x + m.z * v_ref.y + p.x, m.y * v_ref.x + m.w * v_ref.y + p.y);
        bool inside = local.x >= 0.0 && local.y >= 0.0 && local.x <= p.z && local.y <= p.w;
        vec4 s = u_clip_soft[i];
        float cover = (inside || (s.x > 0.5 && s.w > 0.5)) ? 1.0 : 0.0;
        if (inside && s.x > 0.5) {
            float a = u_clip_mask[i] >= 0 ? mask_at(i, local / p.zw) : 1.0;
            float f = clamp((a - s.y) / (s.z - s.y), 0.0, 1.0);
            cover = f * f * (3.0 - 2.0 * f);
        }
        if (u_clip_union[i] > 0) {
            joined = max(joined, cover);
            if (i + 1 < u_clip_count && u_clip_union[min(i + 1, 7)] == u_clip_union[i]) continue;
            cover = joined; joined = 0.0;
        }
        if (cover <= 0.0 && !inside) discard;
        colour *= cover;
    }
    f_colour = colour;
}
"""


@dataclass(frozen=True)
class SDifference:
    """Two pictures of one frame held against each other, in 8-bit steps per channel: the largest and the mean
    difference, and the share of pixels whose every channel lies within ``within``."""

    largest: float
    mean: float
    share_within: float
    within: int


def open_context():
    """A standalone OpenGL context of the moderngl kind for this thread; raises where the machine has none (no
    moderngl, no driver, a machine without a display)."""
    import moderngl  # an optional extra: the Toolbox draws on the CPU without it

    return moderngl.create_standalone_context()


def linear_texels(picture: SPicture) -> np.ndarray:
    """A picture as the reference backend reads it: premultiplied rgba in linear light, float32 ``(h, w, 4)``."""
    rgba = picture.rgba
    straight = rgba.astype(np.float32) if rgba.dtype == np.float32 else lightspace.straight_linear(rgba)
    return lightspace.premultiplied(straight)


def ink_of(texels: np.ndarray, left_px: int, top_px: int) -> tuple[np.ndarray | None, int, int]:
    """The part of a text's picture that holds ink, and where its top left corner lies (``left_px``, ``top_px`` are
    the picture's own); None where nothing is drawn. A text's picture is padded by its box on every side (it may reach
    past the box), and a transparent texel draws nothing, so the padding is not converted or uploaded."""
    alpha = texels[..., 3] > 0
    rows, columns = np.flatnonzero(alpha.any(axis=1)), np.flatnonzero(alpha.any(axis=0))
    if not len(rows):
        return None, left_px, top_px
    top, bottom, left, right = int(rows[0]), int(rows[-1]) + 1, int(columns[0]), int(columns[-1]) + 1
    return texels[top:bottom, left:right], left_px + left, top_px + top


class CGpuCanvas:
    """Draws batches on ``ctx`` (moderngl's API); the program and the pictures' textures are kept by key."""

    def __init__(self, ctx) -> None:
        self.m_ctx = ctx
        self.m_program = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self._m_textures: dict[str, Any] = {}  # moderngl's textures (an optional extra)

    def release(self) -> None:
        for texture in self._m_textures.values():
            texture.release()
        self._m_textures.clear()
        self.m_program.release()

    def forget(self) -> None:
        """Drop the kept textures (another game's pictures may carry the same keys)."""
        for texture in self._m_textures.values():
            texture.release()
        self._m_textures.clear()

    def _upload(self, texels: np.ndarray):
        height_px, width_px = texels.shape[:2]
        data = np.ascontiguousarray(texels, np.float16).tobytes()
        texture = self.m_ctx.texture((width_px, height_px), 4, data, dtype="f2")
        texture.filter = (self.m_ctx.LINEAR, self.m_ctx.LINEAR)
        texture.repeat_x = texture.repeat_y = False
        return texture

    def _texture(self, picture: SPicture):
        texture = self._m_textures.get(picture.key)
        if texture is None:
            texture = self._m_textures[picture.key] = self._upload(linear_texels(picture))
        return texture

    def render(self, frame: SFrame, pictures: IPictureSource | None, size_px: tuple[int, int], drawing: SDrawing,
               seconds: float = 0.0, world: CScene | None = None) -> np.ndarray:  # fmt: skip
        """The UI target of ``frame`` at ``size_px``: (height, width, 4) floats, premultiplied, in linear light."""
        width_px, height_px = size_px
        zoom = max(size_px[0] / (frame.size[0] or size_px[0]), size_px[1] / (frame.size[1] or size_px[1]))
        batches = gpubatch.batch(
            lambda target: canvas.draw(frame, target, pictures, drawing, seconds, world, zoom), drawing.effects
        )
        target = self.m_ctx.framebuffer(color_attachments=[self.m_ctx.texture(size_px, 4, dtype="f2")])
        target.use()
        target.clear(0.0, 0.0, 0.0, 0.0)
        self.m_ctx.enable(self.m_ctx.BLEND)
        self.m_program["u_size"].value = (float(frame.size[0]), float(frame.size[1]))
        texts: list[Any] = []
        try:
            for found in batches:
                self._draw(found, frame, size_px, texts, drawing)
            data = target.read(components=4, dtype="f2")
        finally:
            for texture in texts:
                texture.release()
            target.color_attachments[0].release()
            target.release()
        pixels = np.frombuffer(data, np.float16).reshape(height_px, width_px, 4).astype(np.float32)
        return pixels[::-1].copy()  # the target's first row is the bottom one

    def _draw(self, found: SBatch, frame: SFrame, size_px: tuple[int, int], texts: list, drawing: SDrawing) -> None:
        texture = self._texture(found.picture) if found.picture is not None else None
        if found.kind == "text":
            found, texture = self._text_batch(found, frame, size_px, drawing)
            if texture is None:
                return
            texts.append(texture)
        vertices = found.vertices
        if not len(vertices):
            return
        ctx, program = self.m_ctx, self.m_program
        ctx.blend_func = {
            EBlend.ADD: (ctx.ONE, ctx.ONE),
            EBlend.MULTIPLY: (ctx.DST_COLOR, ctx.ONE_MINUS_SRC_ALPHA),
        }.get(found.blend, (ctx.ONE, ctx.ONE_MINUS_SRC_ALPHA))
        program["u_textured"].value = texture is not None
        if texture is not None:
            texture.repeat_x = texture.repeat_y = found.address == uvmap.REPEAT
            texture.use(0)
            program["u_picture"].value = 0
            if "u_address" in program:
                program["u_address"].value = found.address
        self._clips(found)
        buffer = ctx.buffer(vertices.astype(np.float32).tobytes())
        array = ctx.vertex_array(program, [(buffer, "2f 2f 4f", "in_pos", "in_uv", "in_colour")])
        array.render()
        array.release()
        buffer.release()

    def _clips(self, found: SBatch) -> None:
        program, soft_count = self.m_program, 0
        matrices, places, softs, masks = [], [], [], []
        for record in found.clips:
            a, b, c, d, tx, ty = record.inverse
            matrices.append((a, b, c, d))
            places.append((tx, ty, *record.size))
            softs.append((1.0 if record.is_soft else 0.0, *record.step, 1.0 if record.is_exclusive else 0.0))
            unit = -1
            if record.is_soft and record.picture is not None and soft_count < MAX_SOFT:
                unit = soft_count
                mask = self._texture(record.picture)
                if found.picture is None or found.picture.key != record.picture.key:
                    mask.repeat_x = mask.repeat_y = False  # a mask clamps at its edge, though drawn tiled before
                mask.use(1 + unit)
                program[f"u_mask{unit}"].value = 1 + unit
                soft_count += 1
            masks.append(unit)
        program["u_clip_count"].value = len(matrices)
        if matrices:
            padding = 8 - len(matrices)
            for name, values in (("u_clip_matrix", matrices), ("u_clip_place", places), ("u_clip_soft", softs)):
                if name in program:
                    program[name].value = values + [(0.0, 0.0, 0.0, 0.0)] * padding
            if "u_clip_mask" in program:
                program["u_clip_mask"].value = masks + [-1] * padding
            uvs = [record.uv for record in found.clips] + [uvmap.WHOLE] * padding
            if "u_clip_uv" in program:
                program["u_clip_uv"].value = [uv.matrix[:4] for uv in uvs]
            if "u_clip_uv_at" in program:
                program["u_clip_uv_at"].value = [(*uv.matrix[4:], float(uv.address), 0.0) for uv in uvs]
            if "u_clip_union" in program:
                program["u_clip_union"].value = [record.union for record in found.clips] + [0] * padding

    def _text_batch(
        self, found: SBatch, frame: SFrame, size_px: tuple[int, int], drawing: SDrawing
    ) -> tuple[SBatch, Any | None]:
        """A text drawn by the reference backend into a picture over its box (premultiplied linear light, its glyphs
        from their curves): a quad of its own and its texture, released after the frame; None where it is off the
        target or the batch holds no text."""
        item = found.item
        if item is None:
            return found, None
        zoom_x, zoom_y = size_px[0] / frame.size[0], size_px[1] / frame.size[1]
        min_x, min_y, max_x, max_y = bounds(item.matrix, *item.size)
        pad = max(item.size) if item.style is not None else 0.0  # a text may reach past its box (outline, overflow)
        min_x, min_y = max(min_x - pad, 0.0), max(min_y - pad, 0.0)
        max_x, max_y = min(max_x + pad, frame.size[0]), min(max_y + pad, frame.size[1])
        if max_x <= min_x or max_y <= min_y:
            return found, None
        left_px, top_px = math.floor(min_x * zoom_x), math.floor(min_y * zoom_y)
        width_px, height_px = math.ceil(max_x * zoom_x) - left_px, math.ceil(max_y * zoom_y) - top_px
        image = QImage(max(1, width_px), max(1, height_px), linearcanvas.LINEAR_FORMAT)
        image.fill(QColor.fromRgbF(0.0, 0.0, 0.0, 0.0))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setTransform(QTransform.fromScale(zoom_x, zoom_y) * QTransform.fromTranslate(-left_px, -top_px))
        text_canvas = linearcanvas.CLinearCanvas(painter, drawing)
        text_canvas.text(item)
        painter.end()
        texels, left_px, top_px = ink_of(canvas.pixel_array(image), left_px, top_px)
        if texels is None:
            return found, None
        left, top = left_px / zoom_x, top_px / zoom_y
        right, bottom = (left_px + texels.shape[1]) / zoom_x, (top_px + texels.shape[0]) / zoom_y
        quad = gpubatch.quad_vertices(IDENTITY, (left, top, right, bottom), IDENTITY, (1.0, 1.0, 1.0, 1.0))
        texture = self.m_ctx.texture((texels.shape[1], texels.shape[0]), 4,
                                     np.ascontiguousarray(texels, np.float16).tobytes(), dtype="f2")  # fmt: skip
        texture.filter = (self.m_ctx.NEAREST, self.m_ctx.NEAREST)  # one texel a target pixel: drawn as it was laid
        return SBatch("quads", None, found.blend, found.clips, [quad]), texture


def composite(ui: np.ndarray, scene_srgb: np.ndarray | None = None, background=(30, 30, 34)) -> np.ndarray:
    """The UI target laid over the scene as the game's composite does (``lightspace.compose``); 8-bit sRGB out.
    Without a scene, a flat ``background`` stands behind."""
    if scene_srgb is None:
        scene = np.broadcast_to(lightspace.tint(background), ui.shape[:2] + (3,))
    else:
        scene = mipchain.srgb_to_linear(scene_srgb[..., :3])
    return lightspace.display(lightspace.compose(ui, scene))


def measure(gpu_srgb: np.ndarray, reference_srgb: np.ndarray, within: int = WITHIN) -> SDifference:
    """Two 8-bit pictures of one frame against each other (section 4's colour tolerance: 4 of 255)."""
    if gpu_srgb.shape[:2] != reference_srgb.shape[:2] or not gpu_srgb.size:
        raise ValueError("the two pictures differ in size")
    difference = np.abs(gpu_srgb[..., :3].astype(np.int16) - reference_srgb[..., :3].astype(np.int16))
    largest = difference.max(axis=2)
    return SDifference(float(largest.max()), float(difference.mean()), float((largest <= within).mean()), within)


def is_within(difference: SDifference) -> bool:
    """Whether the GPU's picture passes against the reference's (``WITHIN``, ``MIN_SHARE``)."""
    return difference.within <= WITHIN and difference.share_within >= MIN_SHARE
