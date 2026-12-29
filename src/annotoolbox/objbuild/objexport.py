"""What the object builder exports of the open object, as it is edited: the meshes the scene places as one glTF and
the files it references. No Qt.

``placements(scene)`` turns the scene (``modelkit.modelscene``) into the placed meshes for ``exporting.assembly`` and
the notes of what a glTF cannot carry; ``referenced_files(scene, files)`` lists the object's own files and every file
they name, for ``exporting.run.export_many``. ``CObjectDoc.snapshot`` gives the edited bytes both read.
docs/apps/object-builder.md "Export".
"""

from __future__ import annotations

import numpy as np

from ..exporting.assembly import SPlaced
from ..exporting.models import lod_chain
from ..infra.i18n import tr, trn
from ..modelkit import filecheck, modelscene
from ..modelkit.motion import moves, rest
from ..sources.overlay import normalize

FILE_FORMATS = frozenset({"png", "glb", "json"})  # the converted forms of "with its files": pictures, models, data


def _place_of(part: modelscene.SPart) -> np.ndarray:
    """A part's place at rest: its walk or spin steps at their start, else its own matrix."""
    return rest(part.motion) if part.motion else part.matrix


def placements(
    scene: modelscene.CScene, has_info: bool = False, has_feedback: bool = False
) -> tuple[list[SPlaced], list[str]]:
    """The scene's meshes as placed meshes and the notes of what is not in a glTF: ``has_info`` and ``has_feedback``
    say the object has an info file (boxes, areas) and a feedback file (dummies, loops) that stay out."""
    placed, notes = [], []
    cards = moving = states = cloth = 0
    for part in scene.m_parts:
        if part.banner is not None:
            cards += 1
            continue
        moving += bool(part.motion) and moves(part.motion)
        states += bool(part.when)
        cloth += part.cloth is not None
        textures = tuple(
            (key, material.diffuse) for key, material in sorted(part.materials.items()) if material.diffuse
        )
        matrix = tuple(float(value) for value in _place_of(part).reshape(16))
        placed.append(SPlaced(part.node, part.mesh, matrix, textures))
    if cards:
        notes.append(trn("objects.export_not_cards", cards))
    if moving:
        notes.append(trn("objects.export_not_moving", moving))
    if states:
        notes.append(trn("objects.export_not_states", states))
    if cloth:
        notes.append(trn("objects.export_not_cloth", cloth))
    if count := sum(len(part.animations) for part in scene.m_parts):
        notes.append(trn("objects.export_not_animations", count))
    if count := len(scene.m_sequences):
        notes.append(trn("objects.export_not_sequences", count))
    if count := len(scene.m_effects):
        notes.append(trn("objects.export_not_effects", count))
    if count := len(scene.m_lights):
        notes.append(trn("objects.export_not_lights", count))
    if count := len(scene.m_decals):
        notes.append(trn("objects.export_not_decals", count))
    if has_info:
        notes.append(tr("objects.export_not_info"))
    if has_feedback:
        notes.append(tr("objects.export_not_feedback"))
    return placed, notes


def _effect_textures(files, scene: modelscene.CScene) -> list[str]:
    """The textures the effect files of the scene name (looked up as the viewer's effects find them)."""
    found = []
    resolve = scene.m_resolve
    if resolve is None:
        return found
    for effect in scene.m_effects:
        try:
            names = filecheck.effect_textures(files.read(effect.file), effect.file)
        except (ValueError, OSError, KeyError):  # a file the readers do not take: it is still exported as stored
            continue
        found += [resolve.texture(name, "effect", effect.file) for name in dict.fromkeys(names)]
    return found


def referenced_files(scene: modelscene.CScene, files, own: list[str]) -> list[str]:
    """``own`` (the object's files, edited) and every file the scene looked up and found: meshes with all their levels
    of detail, textures, animations, nested configs and effects with their textures; each path once."""
    found = [*own]
    for reference in scene.m_resolve.m_refs if scene.m_resolve is not None else []:
        if reference.path:
            found += lod_chain(reference.path, files.exists)
    found += [path for path in _effect_textures(files, scene) if path]
    return list(dict.fromkeys(normalize(path) for path in found if path))
