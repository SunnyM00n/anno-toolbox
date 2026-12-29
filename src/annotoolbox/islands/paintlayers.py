"""The paint maths of an island's ground, shared by the editor's ground edits and the island view's bake: which strokes
the island's own materials lay (``painted_strokes``), the box they reach (``stroke_box``), a material map painted by
them (``paint_map``) and the layers the game lays a map's slots into (``layered_weights``). No Qt, no editor."""

from __future__ import annotations

import numpy as np

from .islandground import (
    CGroundMixin,
    paint_strokes,
    painted_layers,
    slot_weights,
    stroke_cover,
    stroke_material,
)

SLOTS = 6  # material slots per texel


def dds_u32(data: bytes):
    """A material map's DDS (one u32 a texel, ``matid`` / ``matalpha``) as a [z, x] array."""
    header = 148 if data[84:88] == b"DX10" else 128
    width = int.from_bytes(data[16:20], "little")
    return np.frombuffer(data[header:], "<u4").reshape(-1, width).copy()


def painted_strokes(strokes: list[dict], order: dict[int, int]) -> list[dict]:
    """The strokes of the island's own materials (``order``: its set's IDs), the ones the paint step lays; a stroke
    without a point or without a number as its material (a hand-edited file) lays nothing and is left out, as
    the island build leaves it."""
    return [
        stroke
        for stroke in strokes
        if stroke.get("points") and stroke_material(stroke) in order and stroke_material(stroke) < 32
    ]


def other_materials(strokes: list[dict], laid: list[dict]) -> int:
    """How many strokes with points are not among the ``laid`` ones: those of a material outside the island's set."""
    return sum(1 for stroke in strokes if stroke.get("points")) - len(laid)


def stroke_box(strokes: list[dict]) -> tuple[float, float, float, float]:
    """The tiles (min_x, min_z, max_x, max_z) the strokes reach."""
    xs = [
        point[0] + sign * float(stroke.get("radius", 4))
        for stroke in strokes
        for point in stroke["points"]
        for sign in (-1, 1)
    ]
    zs = [
        point[1] + sign * float(stroke.get("radius", 4))
        for stroke in strokes
        for point in stroke["points"]
        for sign in (-1, 1)
    ]
    return min(xs), min(zs), max(xs), max(zs)


def paint_map(
    ids, alphas, strokes: list[dict], texels_per_tile: int, order: dict[int, int], clip: tuple | None = None
) -> int:
    """Paint ``strokes`` into one material map (``ids`` per block, ``alphas`` per texel, changed in place): the
    ground under them is read as the game layers it, painted, encoded again by the island build's encoder and put back
    block by block. ``clip``: block-aligned texels (min_x, min_z, max_x, max_z); only the blocks in it are worked and
    put back, with the strokes' whole cover there (a block's words do not depend on its neighbours). Returns the
    blocks changed."""
    texel_count, block = alphas.shape[0], alphas.shape[0] // ids.shape[0]
    box_min_x, box_min_z, box_max_x, box_max_z = stroke_box(strokes)
    if clip is None:
        snapped = [max(0, int(coordinate * texels_per_tile) // block * block) for coordinate in (box_min_x, box_min_z)]
        extent = (
            int(np.ceil(box_max_x * texels_per_tile)) - snapped[0],
            int(np.ceil(box_max_z * texels_per_tile)) - snapped[1],
        )
    else:  # the region is the clip's own square: its texels are exact, never taken through tiles
        snapped, extent = [clip[0], clip[1]], (clip[2] - clip[0], clip[3] - clip[1])
    side = min(texel_count, -(-max(*extent, block) // block) * block)
    start_x, start_z = (min(coordinate, texel_count - side) for coordinate in snapped)
    if (
        box_max_x < 0
        or box_max_z < 0
        or box_min_x * texels_per_tile >= texel_count
        or box_min_z * texels_per_tile >= texel_count
    ):
        return 0
    shift = [
        {
            **stroke,
            "points": [
                [point[0] - start_x / texels_per_tile, point[1] - start_z / texels_per_tile]
                for point in stroke["points"]
            ],
        }
        for stroke in strokes
    ]
    cover = np.zeros((side, side), bool)
    for stroke in shift:
        cover |= stroke_cover(stroke, side, texels_per_tile) > 0
    blocks = cover.reshape(side // block, block, side // block, block).any(axis=(1, 3))
    if clip is not None:
        inside = np.zeros_like(blocks)
        first_x, first_z = clip[0] // block - start_x // block, clip[1] // block - start_z // block
        inside[
            max(first_z, 0) : clip[3] // block - start_z // block, max(first_x, 0) : clip[2] // block - start_x // block
        ] = True
        blocks &= inside
    if not blocks.any():
        return 0
    block_slice = np.s_[start_z // block : (start_z + side) // block, start_x // block : (start_x + side) // block]
    texel_slice = np.s_[start_z : start_z + side, start_x : start_x + side]
    materials, weights = layered_weights(ids[block_slice], alphas[texel_slice], order)
    materials, weights = painted_layers(weights, materials, shift)
    weights = paint_strokes(weights, materials, shift, texels_per_tile)
    new_ids, new_alphas, _ = CPainted(materials, weights.astype(np.float32), order).encode_materials(
        texels_per_tile, {}, block
    )
    ids[block_slice][blocks] = new_ids[blocks]
    texels = np.repeat(np.repeat(blocks, block, 0), block, 1)
    alphas[texel_slice][texels] = new_alphas[texels]
    return int(blocks.sum())


def layered_weights(ids, alphas, order: dict[int, int]) -> tuple[list[int], np.ndarray]:
    """The visible weight of each material per texel as the game lays them (rendering/terrain-materials 1.4): a
    material's coverage is its alphas summed over the slots, the materials go down in the set's order, and the
    first one drawn takes what the others leave (``islandground.slot_weights``, summed per material)."""
    block = alphas.shape[0] // ids.shape[0]
    texel_ids = np.repeat(np.repeat(ids, block, 0), block, 1)
    slot_ids = np.stack([(texel_ids >> np.uint32(5 * slot)) & np.uint32(31) for slot in range(SLOTS)]).astype(np.int64)
    slot_alphas = np.stack(
        [((alphas >> np.uint32(5 * slot)) & np.uint32(31)).astype(np.float32) / 31 for slot in range(SLOTS)]
    )
    bare = ~(slot_alphas > 0).any(axis=0)  # no alpha at all: the first slot's material stands
    materials = sorted(
        {int(material) for material in np.unique(slot_ids[slot_alphas > 0])}
        | {int(material) for material in np.unique(slot_ids[0][bare])}
    )
    weights = slot_weights(slot_ids, slot_alphas, order)
    return materials, np.stack([np.where(slot_ids == material, weights, 0).sum(axis=0) for material in materials])


class CPainted(CGroundMixin):
    """The island build's encoder (``CGroundMixin.encode_materials``) over weights worked out here."""

    def __init__(self, materials: list[int], weights, rank: dict[int, int]) -> None:
        self._m_mats, self._m_weights, self.material_rank = materials, weights, rank

    def material_weights(self, texels_per_tile, material_of):
        return self._m_mats, self._m_weights
