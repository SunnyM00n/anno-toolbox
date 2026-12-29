"""The models of 2070, 1404 and 1701 in the island editor's views, read from the games' own files: a mixin of the
islands that answers the view's ``model`` and ``banner`` from a ``modelread.SModelConfig`` and its ``mesh_glb``
from the meshes (``CRdmModels``: 2070's ``.rdm``; ``grannyviewer.CGrannyModels``: the Granny files of 1404 and 1701).

``model_cfg`` decides per object config whether it draws or stays a marker (a missing or unreadable config or
mesh, said in the Log through ``model_notes``). island-editor "Other games".
"""

from __future__ import annotations

import re
import threading
from typing import Any

from ...formats.rdmglb import rdm_to_glb
from ...formats.rdmread import CRdmReadError
from ...gamedata.assetmodels import CReason, describe
from ...infra.buildcache import write_atomic
from ...infra.i18n import tr, trn
from ...models import modelread
from ...models.cfg import cfg2070
from ...models.modelread import SLeaves, SModelConfig, SPiece, SPlace, SPlacedDecal
from ...render.modellibrary import FOAM_SHADER
from ...render.particlefx import load_efc

NOTES_LISTED = 12  # models named one by one in the Log; the rest are counted
MODEL_SHADER, WATER_SHADER, BANNER_SHADER = 8, 7, 28  # the view's shaders (modelparts.model_parts)


def part(mesh: str, textures: tuple[str, str], color, shader: int, place: SPlace) -> dict:
    """One part in the shape of ``modelparts.model_parts``."""
    return {
        "mesh": mesh,
        "diffuse": textures[0],
        "normal": textures[1],
        "color": list(color),
        "shader": shader,
        "flow": 0.0,
        "flipbook": None,
        "position": list(place.position),
        "rotation": list(place.rotation),
        "scale": list(place.scale),
    }


def leaves_part(leaves: SLeaves) -> dict:
    """The part of a leaf cluster: on the banner shader, its mesh named ``<cfg>|leaves<index>``
    (``leaf_cards`` gives the cards)."""
    return part(f"{leaves.cfg}|leaves{leaves.index}", (leaves.diffuse, ""), leaves.color, BANNER_SHADER, leaves.place)


def decal_part(decal: SPlacedDecal) -> dict:
    """A ``TERRAINDECAL`` in the shape of ``modelparts._decals``: laid on the ground after the streets (2070 draws its
    ground decals there, rendering/frame-2070.md), a decal whose map it cannot find left to the checker texture."""
    return {
        **part("", (decal.diffuse, ""), decal.color, MODEL_SHADER, decal.place),
        "opacity": 1.0, "values": {}, "extents": decal.extents, "kind": "Terrain", "on_streets": True,
        "texcoords": list(decal.texcoords),
    }  # fmt: skip


def leaves_ref(mesh: str) -> tuple[str, int] | None:
    """(cfg, index) of a mesh name ``leaves_part`` gave, None for a mesh part."""
    match = re.fullmatch(r"(.+)\|leaves(\d+)", mesh)
    return (match.group(1), int(match.group(2))) if match and not match.group(1).endswith((".gr2", ".rdm")) else None


def leaf_cards(text: str, index: int) -> dict:
    """The cards of a config's ``index``-th leaf cluster in the shape the view's banner shader takes
    (``rdmbanner.read_banner``): per corner the card's centre, the corner offset, the outward direction, the uv."""
    out: dict[str, list] = {"positions": [], "corners": [], "radial": [], "uvs": [], "indices": []}
    for k, card in enumerate(modelread.cards(cfg2070.parse_cfg(text).billboard_clusters[index])):
        for (sx, sy), (texture_u, texture_v) in zip(modelread.CORNERS, card.uvs, strict=True):
            out["positions"] += card.position
            out["corners"] += [sx * card.reach, sy * card.reach]
            out["radial"] += card.radial
            out["uvs"] += [texture_u, texture_v]
        out["indices"] += [4 * k, 4 * k + 1, 4 * k + 2, 4 * k, 4 * k + 2, 4 * k + 3]
    return out


def rdm_parts(piece: SPiece) -> list[dict]:
    """The parts of a 2070 piece, one per material (the mesh named ``<rdm>|<material index>``); a terrain
    cut-out draws nothing, water draws on the view's water shader."""
    out = []
    for k, surface in enumerate(piece.surfaces or (modelread.SSurface("", "", ""),)):
        if surface.kind == "cutout":
            continue
        color = tuple(
            surface_channel * piece_channel
            for surface_channel, piece_channel in zip(surface.color, piece.color, strict=True)
        )
        shader = WATER_SHADER if surface.kind == "water" else FOAM_SHADER if surface.kind == "foam" else MODEL_SHADER
        out.append(part(f"{piece.mesh}|{k}", (surface.diffuse, surface.normal), color, shader, piece.place))
    return out


class CConfigModels:
    """Models read from the games' configs. A subclass sets ``tree2070`` (the game's files) and implements
    ``model_config``, ``_mesh_problem``, ``_piece_parts`` and ``mesh_glb``; the cache and locks are
    ``IslandEditor``'s."""

    m_tree2070: Any  # the game's files (``CSourceTree`` or another game's tree; None without them)
    m_notes: list[str]  # what could not be read and is left out

    def model_config(self, cfg: str) -> SModelConfig:
        """What a model config draws: its pieces, the configs it nests, its leaf clusters."""
        raise NotImplementedError

    def _mesh_problem(self, mesh: str) -> str:
        """Why a mesh cannot be drawn ("" when it can, as far as can be told without decoding it)."""
        raise NotImplementedError

    def _piece_parts(self, piece: SPiece) -> list[dict]:
        raise NotImplementedError

    def resolver_source(self) -> tuple[object, str]:
        """The game's files and key the models' names are looked up in (``IslandEditor.resolver``)."""
        game = getattr(self, "m_game", None)
        return self.m_tree2070, game.key if game is not None else "anno2070"

    def textures_of(self, cfg: str):
        """A texture name of ``cfg`` -> what the view loads (``Resolver.shown``: a missing one draws as missing)."""
        resolve = self.resolver()
        return lambda name: resolve.shown(name, owner=cfg)

    def file_problems(self) -> list[tuple[str, str, str]]:
        rows = super().file_problems()
        return rows + [(mesh, why, "") for mesh, why in sorted(self._model_state()[1].items()) if why]

    def _model_state(self) -> tuple[dict, dict, dict, threading.Lock]:
        if not hasattr(self, "_m_models_read"):
            self._m_models_read = ({}, {}, {}, threading.Lock())  # cfg -> problem, mesh -> problem, decoded, guard
        return self._m_models_read

    def model_cfg(self, cfg: str) -> str:
        """``cfg`` when it draws something, else "" (the object is a marker; ``model_notes`` says why)."""
        problems, _bad, _decoded, guard = self._model_state()
        with guard:
            if cfg in problems:
                return "" if problems[cfg] else cfg
        problems[cfg] = self._problem(cfg)
        return "" if problems[cfg] else cfg

    def _problem(self, cfg: str) -> str:
        try:
            model = self.model_config(cfg)
            found = [self._mesh_problem(piece.mesh) for piece in model.pieces]
            drawn = (  # an effect counts when the view lays a sprite of it (a model effect is not converted)
                not all(found)
                or bool(model.leaves or model.files)
                or any(self.m_tree2070.exists(decal.diffuse) for decal in model.decals)
                or any(self.effect(placed.file) for placed in model.effects)
            )
        except Exception as exc:  # a config the reader does not take: a marker, said in the Log
            return tr("islands.config_not_read", error=f"{type(exc).__name__}: {exc}")
        if drawn:
            return ""
        if model.decals and not found:  # a ground decal whose map is not in the game's files: a pin stands
            return f"{CReason.UNREADABLE}: " + tr("islands.source_not_game", source=model.decals[0].diffuse)
        return found[0] if found else CReason.EMPTY  # a light or an empty config: nothing to model

    def model_notes(self) -> list[str]:
        """The configs drawn as markers and the meshes left out of the others, and why, for the Log."""
        problems, bad = self._model_state()[:2]
        notes = []
        markers = sorted((config, why) for config, why in problems.items() if why)
        left_out = sorted((mesh, why) for mesh, why in bad.items() if why)
        for title, rows in (
            (trn("islands.model_configs_drawn_markers", len(markers)), markers),
            (trn("islands.meshes_left_out_models", len(left_out)), left_out),
        ):
            if rows:
                notes.append(title)
                notes += [tr("islands.name_why", name=name, why=describe(why)) for name, why in rows[:NOTES_LISTED]]
                if len(rows) > NOTES_LISTED:
                    notes.append(tr("islands.and_n_more", n=len(rows) - NOTES_LISTED))
        return notes

    def model(self, cfg: str) -> dict:
        model = self.model_config(cfg)
        parts = [
            model_part
            for piece in model.pieces
            if not self._mesh_problem(piece.mesh)
            for model_part in self._piece_parts(piece)
        ]
        parts += [leaves_part(leaves) for leaves in model.leaves]
        nested = [
            {"cfg": path, "position": list(at.position), "rotation": list(at.rotation), "scale": list(at.scale)}
            for path, at in model.files
        ]
        effects = [
            {
                "file": effect.file,
                "position": list(effect.place.position),
                "rotation": list(effect.place.rotation),
                "scale": list(effect.place.scale),
                "color": list(effect.color) if effect.color else None,
                "started": effect.is_started,
            }
            for effect in model.effects
        ]
        return {"parts": parts, "files": nested, "effects": effects, "decals": [decal_part(d) for d in model.decals]}

    def effect(self, path: str) -> list:
        """The sprite emitters of a 2070 effect file (``particlefx``); what is not a sprite is listed in ``notes``."""
        tree = self.m_tree2070
        found, left = load_efc(tree.read_text(path), path, self.textures_of(path))
        for why in left:
            note = tr("islands.effect_left_out", why=why)
            if note not in self.m_notes:
                self.m_notes.append(note)
        return found

    def effect_texture_png(self, key: str) -> bytes:
        """An effect's texture (the game file ``effect`` named) as PNG."""
        return self.texture_png(key)

    def banner(self, ref: str) -> dict:
        """A leaf cluster's cards (``<cfg>|leaves<index>``), which the view turns to the camera."""
        found = leaves_ref(ref)
        if found is None:
            raise FileNotFoundError(tr("islands.not_leaf_cluster", ref=ref))
        return leaf_cards(self.m_tree2070.read_text(found[0]), found[1])


class CRdmModels(CConfigModels):
    """2070's models: configs read with ``modelread`` (textures found as the game finds them), ``.rdm`` meshes
    drawn one part per material."""

    def model_config(self, cfg: str) -> SModelConfig:
        return modelread.read_config(self.m_tree2070.read_text(cfg), self.textures_of(cfg), cfg)

    def _mesh_problem(self, mesh: str) -> str:
        bad = self._model_state()[1]
        if mesh not in bad:
            bad[mesh] = "" if self.m_tree2070.exists(mesh) else tr("islands.not_games_files")
        return bad[mesh] and f"{mesh}: {bad[mesh]}"

    def _piece_parts(self, piece: SPiece) -> list[dict]:
        parts = rdm_parts(piece)
        if any(
            model_part["shader"] == FOAM_SHADER for model_part in parts
        ):  # a foam sheet's speeds and opacity come from its vertices
            speeds = modelread.mesh_foam_values(self.m_tree2070.read_bytes, piece.mesh)
            for model_part in parts:
                if model_part["shader"] == FOAM_SHADER:
                    model_part["foam"] = list(speeds)
        return parts

    def mesh_glb(self, ref: str) -> bytes:
        """One material of a 2070 mesh (``<rdm>|<material index>``) as binary glTF, made once."""
        rdm, _, material = ref.rpartition("|")
        out = self._cached(ref + "|rdm2070", ".glb")
        with self._lock(out):
            if not out.is_file():
                try:
                    write_atomic(out, rdm_to_glb(self.m_tree2070.read_bytes(rdm), int(material)))
                except (CRdmReadError, ValueError) as exc:
                    raise FileNotFoundError(tr("islands.cannot_read_mesh", ref=ref, error=exc)) from exc
        return out.read_bytes()
