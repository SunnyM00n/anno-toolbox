"""Granny skeletons, skins and animations (``formats.grannyanim``) as the RDM records the view's rig and the RDM
toolchain take: a skeleton's bones as joints (the rigid part of each inverse bind), an animation sampled every time
step into keys, each track group against the skeleton of its model (rigid locals from the posed places, so a
parent's scale moves its children right), a mesh's bone numbers through its bindings into its model's skeleton (a
rigid mesh as a one-bone skin).

``granny_skeleton``, ``granny_animation`` and ``granny_skin`` are the entries. docs/formats/granny.md "Skeletons,
animations and curves".
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import replace

import numpy as np

from ..formats import grannyanim
from ..formats.rdmread import SAnimation, SJoint, SKeyframe, SMesh, SSkeleton, STrack, SVertexElement
from .meshxform import qconj
from .skinning import matrix_quat, quat_matrix

PIN_BIT = 0x80  # a cloth vertex is pinned when its colour's blue byte has the top bit (granny.md "Cloth")
FRAME_RATE = 30  # a Granny animation sampled this often when it names no time step


# Granny skeletons, skins and animations in the view's rig records


def granny_local(position, orientation, scale_shear) -> np.ndarray:
    """A Granny bone transform for column vectors: move x turn x scale-shear (stored row by row, so transposed)."""
    matrix = np.identity(4)
    matrix[:3, :3] = quat_matrix(orientation) @ np.asarray(scale_shear, float).reshape(3, 3).T
    matrix[:3, 3] = position
    return matrix


def rigid_part(matrix: np.ndarray) -> np.ndarray:
    """Places [..., 4, 4] without their scale and shear: the nearest rotation (polar decomposition), the move."""
    matrix = np.asarray(matrix, float)
    left, _s, right_transposed = np.linalg.svd(matrix[..., :3, :3])
    left[..., :, -1] *= np.sign(np.linalg.det(left @ right_transposed))[
        ..., None
    ]  # a mirrored place: keep it a rotation
    out = np.broadcast_to(np.identity(4), matrix.shape).copy()
    out[..., :3, :3], out[..., :3, 3] = left @ right_transposed, matrix[..., :3, 3]
    return out


def granny_skeleton(skeleton: grannyanim.SSkeleton) -> SSkeleton:
    """A Granny skeleton as an RDM skeleton: per bone the rigid part of its inverse bind (scale and shear left out:
    exact while a bone's scale stays as bound, granny.md "Skeletons, animations and curves")."""
    joints = []
    for bone in skeleton.bones:
        bind = rigid_part(np.linalg.inv(np.asarray(bone.inverse_world, float).reshape(4, 4).T))
        inverse = np.linalg.inv(bind)
        joints.append(SJoint(bone.name, tuple(inverse[:3, 3]), qconj(matrix_quat(inverse[:3, :3])), bone.parent,
                            (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)))  # fmt: skip
    return SSkeleton(joints, 0)


def posed_places(skeleton: grannyanim.SSkeleton, local: dict[str, tuple]) -> list[np.ndarray]:
    """Each bone's place in the model, scale and shear included: ``local`` the posed (position, orientation,
    scale-shear) by bone name, a bone without one at its rest transform."""
    world: list[np.ndarray] = []
    for bone in skeleton.bones:
        matrix = granny_local(*local.get(bone.name, (bone.position, bone.orientation, bone.scale_shear)))
        world.append(matrix if bone.parent is None or bone.parent >= len(world) else world[bone.parent] @ matrix)
    return world


def _rigid_locals(skeleton: grannyanim.SSkeleton, world: list[np.ndarray]) -> np.ndarray:
    places = rigid_part(np.stack(world))
    parents = np.array([bone.parent if bone.parent is not None and bone.parent < k else -1
                        for k, bone in enumerate(skeleton.bones)])  # fmt: skip
    local = np.linalg.inv(places)[np.maximum(parents, 0)] @ places
    return np.where((parents < 0)[:, None, None], places, local)


def unique_joint_names(skeletons: Sequence[grannyanim.SSkeleton]) -> list[list[str]]:
    """Per skeleton the names its bones take as RDM joints: their own, but a name an earlier skeleton has already
    taken gets the skeleton's in front (``Bip02/Dummy01``), since RDM tracks find a joint by name and the RDM games
    merge a file's skeletons into one (two figures of one model can share a helper bone's name)."""
    seen: set[str] = set()
    out = []
    for skeleton in skeletons:
        names = []
        for bone in skeleton.bones:
            name, more = bone.name, 1
            while name in seen:
                name, more = f"{skeleton.name}/{bone.name}" + (f"_{more}" if more > 1 else ""), more + 1
            seen.add(name)
            names.append(name)
        out.append(names)
    return out


def granny_animation(
    animation: grannyanim.SAnimation,
    skeletons: Sequence[grannyanim.SSkeleton],
    joint_names: Sequence[Sequence[str]] | None = None,
) -> SAnimation:
    """An animation sampled every time step into RDM keys, every track group of it (one per model it moves) against
    the skeleton it pairs with (``SAnimation.paired``): each bone of that skeleton gets a key per step, its rigid local
    taken from the posed places (a parent's scale moves its children right), named as ``joint_names`` names it (default:
    the bone's name). A group no skeleton names is left out while another group pairs; when none does (no skeleton,
    or 1404's clip of another level of detail, whose bones are named for it), each track is its own curves with scale
    and shear left out. A name keyed by an earlier group keeps that group's keys."""
    step = animation.time_step if animation.time_step > 1e-4 else 1.0 / FRAME_RATE
    count = max(1, math.ceil(animation.duration / step - 1e-6))  # the last key at the end, not a step short of it
    times = [min(k * step, animation.duration) for k in range(count + 1)]
    keys: dict[str, list[SKeyframe]] = {}
    pairs = animation.paired(skeletons)
    is_any_paired = any(k is not None for _group, k in pairs)
    for group, k in pairs:
        if k is None and is_any_paired:
            continue
        skeleton = skeletons[k] if k is not None else None
        names = list(joint_names[k]) if k is not None and joint_names is not None else None
        for name, track_keys in _group_keys(group, skeleton, times, names).items():
            keys.setdefault(name, track_keys)
    rate = max(1, round(1.0 / step))
    return SAnimation(
        animation.name,
        round(animation.duration * 1000),
        rate,
        [STrack(track_name, k) for track_name, k in keys.items()],
    )


def _group_keys(
    group: grannyanim.STrackGroup,
    skeleton: grannyanim.SSkeleton | None,
    times: list[float],
    names: list[str] | None = None,
) -> dict[str, list[SKeyframe]]:
    """One track group's keys at ``times`` by joint name (``names``, one per bone; default the bones' own): every
    bone of ``skeleton`` posed, else each track alone."""
    tracks = group.by_name()
    keys: dict[str, list[SKeyframe]] = {}
    for time in times:
        local = {name: track.at(time) for name, track in tracks.items()}
        if skeleton is None:
            pairs = [
                (name, granny_local(position, orientation, (1, 0, 0, 0, 1, 0, 0, 0, 1)))
                for name, (position, orientation, _s) in local.items()
            ]
        else:
            rigid = _rigid_locals(skeleton, posed_places(skeleton, local))
            joint_names = names or [bone.name for bone in skeleton.bones]
            pairs = list(zip(joint_names, rigid, strict=True))
        for name, matrix in pairs:
            keys.setdefault(name, []).append(SKeyframe(qconj(matrix_quat(matrix[:3, :3])), tuple(matrix[:3, 3]), time))
    return keys


def granny_skin(mesh, skeletons: list[grannyanim.SSkeleton], owner: int | None) -> tuple | None:
    """(skeleton number, joints [n, 4], weights [n, 4]) of a Granny mesh: its bone numbers through its bindings'
    names into its model's skeleton (the first that names them all without one); a rigid mesh moves whole with
    its first binding's bone. None when no skeleton has its bones."""
    names = [bone_name for bone_name in mesh.bones if bone_name]
    if not names:
        return None
    candidates = [owner] if owner is not None and owner < len(skeletons) else []
    candidates += [k for k, skeleton in enumerate(skeletons) if set(names) <= set(skeleton.index())]
    if not candidates:
        return None
    skeleton_index = candidates[0]
    index = skeletons[skeleton_index].index()
    lookup = np.array([index.get(bone_name, 0) for bone_name in mesh.bones] or [0], np.int64)
    count = len(mesh.positions)
    joints, weights = np.zeros((count, 4), np.int64), np.zeros((count, 4), np.float32)
    if mesh.bone_indices is None:
        joints[:, 0], weights[:, 0] = index.get(names[0], 0), 1.0
        return skeleton_index, joints, weights
    raw = np.clip(np.asarray(mesh.bone_indices, np.int64)[:, :4], 0, len(lookup) - 1)
    joints[:, : raw.shape[1]] = lookup[raw]
    if mesh.bone_weights is None:
        weights[:, 0] = 1.0
    else:
        bone_weights = np.asarray(mesh.bone_weights, np.float32)[:, :4]
        weights[:, : bone_weights.shape[1]] = bone_weights
        total = weights.sum(axis=1, keepdims=True)
        weights = np.where(total > 0, weights / np.maximum(total, 1e-9), np.array([1.0, 0, 0, 0], np.float32))
    return skeleton_index, joints, weights


def pinned(colors) -> bool:
    """Whether vertex colours pin a mesh as cloth (a vertex's blue byte with the top bit)."""
    return colors is not None and any(_pinned(colour) for colour in colors)


def subdivided(mesh, rounds: int):
    """A cloth mesh (``grannyglb.SGrannyMesh`` with colours) with every triangle split into four, ``rounds`` times:
    a new vertex at each edge's middle, shared by both triangles of the edge, its values the ends' mean; it is pinned
    only when both ends are (granny.md "Cloth": 1701 subdivides its coarse cloth, inferred)."""
    for _ in range(rounds):
        mesh = _split(mesh)
    return mesh


def _split(mesh):
    """One round of ``subdivided``."""
    columns = [list(mesh.positions), list(mesh.normals), list(mesh.uvs), list(mesh.colors)]
    middle: dict[tuple[int, int], int] = {}

    def mid(index_a: int, index_b: int) -> int:
        key = (min(index_a, index_b), max(index_a, index_b))
        if key not in middle:
            middle[key] = len(columns[0])
            for values in columns:
                values.append(tuple((x + y) / 2 for x, y in zip(values[index_a], values[index_b], strict=True)))
            normal, colors = columns[1][-1], columns[3]
            columns[1][-1] = tuple(
                component / (math.sqrt(sum(part * part for part in normal)) or 1.0) for component in normal
            )
            last_colour, pin = colors[-1], _pinned(colors[index_a]) and _pinned(colors[index_b])
            colors[-1] = (
                last_colour[0],
                last_colour[1],
                max(last_colour[2], 128 / 255) if pin else min(last_colour[2], 127 / 255),
                last_colour[3],
            )
        return middle[key]

    groups = []
    for name, tris in mesh.groups:
        out = []
        for index_a, index_b, index_c in zip(tris[0::3], tris[1::3], tris[2::3], strict=True):
            mid_ab, mid_bc, mid_ca = mid(index_a, index_b), mid(index_b, index_c), mid(index_c, index_a)
            out += [index_a, mid_ab, mid_ca, mid_ab, index_b, mid_bc, mid_ca, mid_bc, index_c, mid_ab, mid_bc, mid_ca]
        groups.append((name, out))
    positions, normals, uvs, colors = columns
    return replace(mesh, positions=positions, normals=normals, uvs=uvs, groups=groups, colors=colors,
                   bone_indices=None, bone_weights=None)  # fmt: skip


def _pinned(colour) -> bool:
    return bool(round(colour[2] * 255) & PIN_BIT)


def colour_record(mesh, indices: list[int]) -> SMesh:
    """A Granny mesh's colours as an RDM mesh of one colour element, bytes B, G, R, A as 2070 stores them, for the
    cloth's pins (``clothsim.vertex_pins``)."""
    raw = bytes(round(min(max(colour[k], 0.0), 1.0) * 255) for colour in mesh.colors for k in (2, 1, 0, 3))
    return SMesh(
        mesh.name, (SVertexElement(5, 5, 0, 1),), 0, 1, len(mesh.colors), 4, raw, indices, [], None, (0.0,) * 6, 0
    )
