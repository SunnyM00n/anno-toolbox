"""What the editor's 3D view puts on the device: the terrain's buffers, the models' maps and meshes, and one
``CBatch`` per model with its instances, brought up to an edit within a frame's budget.

``CUploads`` is a part of ``desktoprender.CRenderer``, which sets the state it reads; ``_sync_batches`` is the entry
of a frame (island-editor-view "The 3D view").
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any

import numpy as np

from ...render import viewcolors
from ...render.cull import CInstanceCells, CTerrainChunks, reach
from ...render.gamemaps import droppable
from ...render.island.desktopgeometry import pin_mesh, pin_scale, terrain_vertices
from ...render.light import srgb_hex
from ...render.modellibrary import BANNER_SHADER, bounds, instance_matrices
from .desktopbatches import PASSES, CBatch, CInstanceSets, level_meshes

if TYPE_CHECKING:
    from ...islands.editmodel import SChange
    from ...render.modellibrary import CModelLibrary
    from ..editsession import CEditSession

FRAME_BUDGET_S = 0.03  # what one frame's scene uploads may take (the rest follows in the next frames)


def shrink(
    raw: bytes, size_px: tuple[int, int], component_count: int, dropped_levels: int
) -> tuple[tuple[int, int], bytes]:
    """A map's pixels halved (each texel the mean of four) once per level the quality drops (``gamemaps.droppable``)."""
    width_px, height_px = size_px
    halvings = droppable(width_px, height_px, max(size_px).bit_length(), dropped_levels)
    if not halvings:
        return size_px, raw
    pixels = np.frombuffer(raw, np.uint8).reshape(height_px, width_px, component_count).astype(np.float32)
    for _ in range(halvings):
        height_px, width_px = height_px // 2, width_px // 2
        pixels = (
            pixels[: height_px * 2, : width_px * 2]
            .reshape(height_px, 2, width_px, 2, component_count)
            .mean(axis=(1, 3))
        )
    return (width_px, height_px), np.ascontiguousarray(np.round(pixels).astype(np.uint8)).tobytes()


class CUploads:
    """The uploads of ``CRenderer``."""

    # the renderer's state the uploads use (``desktoprender.CRenderer`` sets it)
    m_session: CEditSession
    m_ctx: Any  # the view's graphics context (QRhi's or moderngl's)
    m_library: CModelLibrary | None
    m_prog: dict
    m_textures: dict
    m_meshes: dict
    m_batches: dict[tuple, CBatch]
    m_size_tiles: float
    _m_dropped_levels: int
    _m_scene_serial: int
    _m_sync_left: int
    _m_is_shown_game_terrain: bool
    _m_dots: Any  # the dots' vertex array (None: made again, False: no dots)
    _request_models: Callable[[], None]
    _all_batches: Callable[[], Iterable[CBatch]]

    def _upload_terrain(self) -> None:
        session = self.m_session
        width = session.m_width_samples
        self._m_terrain_heights = session.m_heights
        self.m_terrain_vbo = self.m_ctx.buffer(
            terrain_vertices(session.m_heights, session.m_step_tiles).tobytes(), dynamic=True
        )
        self.m_terrain_chunks = CTerrainChunks(width, session.m_step_tiles)
        self.m_terrain_chunks.set_heights(session.m_heights)
        self.m_terrain_ibo = self.m_ctx.buffer(self.m_terrain_chunks.m_indices.tobytes())
        self.m_terrain_vao = self.m_ctx.vertex_array(
            self.m_prog["terrain"],
            [(self.m_terrain_vbo, "3f 3f", "pos", "normal")],
            index_buffer=self.m_terrain_ibo,
            index_element_size=4,
            skip_errors=True,
        )
        self._m_is_shown_game_terrain = False

    def _update_terrain(self, box, game: np.ndarray | None) -> None:
        session = self.m_session
        heights = game if game is not None else session.m_heights
        if (game is not None) != self._m_is_shown_game_terrain:
            box = (0, 0, session.m_size_tiles, session.m_size_tiles)
            self._m_is_shown_game_terrain = game is not None
        if box is None:  # no height edit and the same terrain shown
            return
        first_row, last_row = (
            max(0, box[1] * session.m_samples_per_tile - 1),
            min(session.m_width_samples, box[3] * session.m_samples_per_tile + 2),
        )
        vertices = terrain_vertices(heights, session.m_step_tiles, slice(first_row, last_row))
        self.m_terrain_vbo.write(vertices.tobytes(), offset=first_row * session.m_width_samples * 24)
        self.m_terrain_chunks.set_heights(heights)

    def _gpu_texture(self, key: str, is_srgb: bool):
        if key in self.m_textures:
            return self.m_textures[key]
        library = self.m_library
        data: Any = library.texture(key) if library else None  # (w, h, components, pixels), False, or None
        if library is None or data is None:
            return None  # still loading
        if data is False:  # a colour map that is not there or does not decode: the missing-file checker
            missing = key[:2] in ("d:", "fx") and viewcolors.missing_texture(self.m_ctx, self.m_textures)
            return self.m_textures.setdefault(key, missing or None)
        width_px, height_px, component_count, raw = data
        if raw is None:  # uploaded once, the pixels dropped (``drop_pixels``)
            return self.m_textures.get(key)
        internal_format = (0x8C43 if component_count == 4 else 0x8C41) if is_srgb else None  # SRGB8_ALPHA8, SRGB8
        (width_px, height_px), raw = shrink(raw, (width_px, height_px), component_count, self._m_dropped_levels)
        texture = self.m_ctx.texture((width_px, height_px), component_count, raw, internal_format=internal_format)
        texture.build_mipmaps()
        texture.anisotropy = 8.0
        texture.repeat_x = texture.repeat_y = True
        self.m_textures[key] = texture
        self._m_scene_serial += 1  # a cut-out map in: the shadow map is drawn again
        library.drop_pixels(key)  # the particles read only an effect map's size
        return texture

    def _vaos(self, vertices: np.ndarray, indices: np.ndarray, has_banner: bool) -> dict:
        ctx = self.m_ctx
        vbo, ibo = ctx.buffer(vertices.tobytes()), ctx.buffer(indices.tobytes())
        vertex_format = (
            ("3f 3f 2f 2f", "pos", "normal", "uv", "corner") if has_banner else ("3f 3f 2f", "pos", "normal", "uv")
        )
        out = {}
        for name in ("banner", "depth_banner", "pick_banner") if has_banner else ("model", "depth_model", "pick_model"):
            out[name.split("_")[0]] = (vbo, ibo, vertex_format, self.m_prog[name])
        return out

    def _bind(self, spec: tuple[Any, Any, tuple, Any], instances) -> object:
        """A mesh's VAO with the instance buffer ``inst``."""
        vbo, ibo, vertex_format, program = spec
        return self.m_ctx.vertex_array(
            program,
            [(vbo, *vertex_format), (instances, "16f/i", "inst")],
            index_buffer=ibo,
            index_element_size=4,
            skip_errors=True,
        )

    def _make_vaos(self, batch: CBatch) -> None:
        """The batch's instance sets (one buffer per level and pass) and its meshes' VAOs: per pass and level the
        meshes drawn at that level (``level_meshes``), picking's over every instance."""
        if batch.m_parts is None:
            raise ValueError(f"{batch.m_key}: its model is not in, so it has no meshes to draw")
        batch.release_draws()
        self._m_scene_serial += 1
        batch.m_sets = {name: CInstanceSets(self.m_ctx, batch.m_count, batch.m_levels) for name in PASSES}
        batch.m_vaos = []
        for (part, spec), per in zip(
            batch.m_parts, level_meshes(batch.m_parts, batch.m_lods, batch.m_levels), strict=True
        ):
            kind = "banner" if part.get("shader") == BANNER_SHADER else "model"
            vaos = {"pick": self._bind(spec["pick"], batch.m_inst)}
            for name in PASSES:
                buffers = batch.m_sets[name].m_buffers
                vaos[name] = [[self._bind(level_spec[kind if name == "model" else "depth"], buffers[k]) for level_spec in specs]
                              for k, specs in enumerate(per)]  # fmt: skip
            batch.m_vaos.append((part, vaos))

    def _mesh_specs(self, key: tuple, vertices: np.ndarray, indices: np.ndarray, has_banner: bool) -> dict:
        """A mesh's buffers and programs per pass (``_vaos``), made once per mesh."""
        if key not in self.m_meshes:
            self.m_meshes[key] = self._vaos(vertices, indices, has_banner=has_banner)
        return self.m_meshes[key]

    def _batch_parts(self, batch: CBatch) -> list | None:
        layer, name = batch.m_key
        if layer == "markers":
            size = pin_scale(self.m_size_tiles)
            if "pin" not in self.m_meshes:
                self.m_meshes["pin"] = self._vaos(*pin_mesh(size), has_banner=False)
            color = viewcolors.MARKER_COLORS.get(name, 0xFFFFFF)
            part = {"shader": 8, "color": srgb_hex(color), "diffuse": "", "normal": "", "matrix": np.identity(4, "f4"),
                    "emissive": 0.35, "marker": True}  # fmt: skip
            batch.m_box = (np.array([-0.55, 0, -0.55], "f4") * size, np.array([0.55, 2.45, 0.55], "f4") * size)
            batch.m_reach = reach(batch.m_box)
            return [(part, self.m_meshes["pin"])]
        if self.m_library is None or not name or not self.m_library.ready(name):
            return None
        parts = self.m_library.parts(name) or []  # a ready model has its parts
        meshes, out = {}, []
        batch.m_lods, batch.m_levels, batch.m_lods_waiting = {}, 1, []
        batch.m_is_lean = not self.m_library.full(name)  # the game's look draws it: its parts' boxes alone (picking)
        for model_part in parts:
            prims: Any = (
                self.m_library.box(model_part["mesh_key"])
                if batch.m_is_lean
                else self.m_library.mesh(model_part["mesh_key"])
            ) or []
            meshes[model_part["mesh_key"]] = prims
            kind = "box" if batch.m_is_lean else "mesh"
            for k, (vertices, indices) in enumerate(prims):
                out.append(
                    (
                        model_part,
                        self._mesh_specs(
                            (model_part["mesh_key"], kind, k), vertices, indices, model_part["shader"] == BANNER_SHADER
                        ),
                    )
                )
            if batch.m_is_lean:
                continue
            levels = self.m_library.lods(model_part)
            if levels is None:
                batch.m_lods_waiting.append(model_part)
            if levels and model_part["shader"] != BANNER_SHADER:
                coarser = [[self._mesh_specs((model_part["mesh_key"], "lod", level, k), level_vertices, i, False)
                            for k, (level_vertices, i) in enumerate(prims)]
                           for level, prims in enumerate(levels, 1)]  # fmt: skip
                batch.m_lods[id(model_part)] = coarser  # pattern: ok (the batch's parts hold the dict)
                batch.m_levels = max(batch.m_levels, len(levels) + 1)
        batch.m_box = bounds(parts, meshes)
        batch.m_reach = reach(batch.m_box)
        if batch.m_box is not None:
            batch.m_radius_m = max(1.0, float(np.linalg.norm(batch.m_box[1] - batch.m_box[0])) / 2)
        return out

    def _sync_batches(self, change: SChange) -> None:
        session = self.m_session
        if change.did_change_structure:
            self._m_scene_serial += 1
            self._request_models()
            for key in [batch_key for batch_key in self.m_batches if batch_key not in session.m_batches]:
                self.m_batches.pop(key).release_draws()
            for key, rows in session.m_batches.items():
                batch = self.m_batches.get(key)
                if batch is None:
                    self.m_batches[key] = CBatch(key, rows)
                elif batch.m_entries is not rows or len(rows) != batch.m_count:  # the change's own come below
                    batch.m_entries, batch.m_is_dirty = rows, True  # every batch made again took 0.14 s a placement
            self._m_dots = None
        for entry in change.entries:
            batch = self.m_batches.get(entry.batch)
            if batch is not None:
                batch.m_is_dirty = True
                if batch.m_parts is None:
                    self._m_dots = None
        start, self._m_sync_left = time.perf_counter(), 0
        for batch in self._all_batches():
            if (batch.m_is_dirty or batch.m_inst is None) and time.perf_counter() - start > FRAME_BUDGET_S:
                self._m_sync_left += 1  # a continental island's thousands of batches took seconds in one frame
                continue
            if batch.m_is_dirty or batch.m_inst is None:
                self._write_instances(batch)
                if batch.m_parts is None:
                    self._m_dots = None  # its dots (``_dots_vao``) come from the matrices just written
            library = self.m_library  # parts wait for coarser levels only where there is one
            if batch.m_parts is None or (
                library is not None and any(library.lods(part) is not None for part in batch.m_lods_waiting)
            ):
                ready = batch.m_key[0] == "markers" or (
                    self.m_library is not None and self.m_library.ready(batch.m_key[1])
                )
                if ready and time.perf_counter() - start > FRAME_BUDGET_S:
                    self._m_sync_left += 1  # its meshes and buffers on the device: in a later frame
                    continue
                parts = self._batch_parts(batch)  # the model arrived, or coarser levels of its parts did
                if parts is not None:
                    self._m_dots = None if batch.m_parts is None else self._m_dots
                    batch.m_parts = parts
                    self._make_vaos(batch)

    def _write_instances(self, batch: CBatch) -> None:
        rows = batch.m_entries
        count = len(rows)
        positions = np.array([entry.position for entry in rows], "f4").reshape(count, 3)
        rotations = np.array([entry.rotation for entry in rows], "f4").reshape(count, 4)
        scales = np.array(
            [entry.scale if isinstance(entry.scale, list) else [entry.scale] * 3 for entry in rows], "f4"
        ).reshape(count, 3)
        scales[[not entry.shown for entry in rows]] = 0
        matrices = (
            instance_matrices(positions, rotations, scales, self.m_size_tiles) if count else np.zeros((0, 4, 4), "f4")
        )
        batch.m_mats, batch.m_version = matrices, batch.m_version + 1
        self._m_scene_serial += 1
        if batch.m_key[0] == "markers" and count:  # a pin is the pin's size, not its object's (a decal's) scale
            matrices = instance_matrices(positions, rotations, (scales != 0).astype("f4"), self.m_size_tiles)
        data = np.ascontiguousarray(matrices.transpose(0, 2, 1)).tobytes()
        batch.m_cells = CInstanceCells(matrices) if count else None
        if batch.m_inst is None or batch.m_count != count:
            if batch.m_inst is not None:
                batch.m_inst.release()
            batch.m_inst = self.m_ctx.buffer(data or bytes(64), dynamic=True)
            batch.m_count = count
            if batch.m_parts is not None:
                self._make_vaos(batch)
        elif data:
            batch.m_inst.write(data)
        for sets in batch.m_sets.values():
            sets.m_key = None  # the instances moved: written again
        batch.m_is_dirty = False
