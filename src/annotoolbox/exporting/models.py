"""Models exported as glTF: an ``.rdm`` through the RDM toolchain (docs/guides/rdm-gltf.md), a Granny ``.gr2`` the same way
once it is RDM records (``rdm.grannygltf``: meshes, skeletons, its animations and those of the animation folder), a
model config (``.cfg``) as the meshes it names. A ``.gr2`` also goes to ``.rdm`` files for one RDM game (``rdm.grannyrdm``).

``.glb`` is the default form. An ``.rdm`` keeps exactly what the file holds; the options choose the axes, ``strict``
values, the LOD files beside it, the textures as PNG and the animation files of a folder that move it. A config
exports each ``.rdm`` and ``.gr2`` it names as a glTF of its own. A mesh that cannot be exported is named in the notes.
docs/guides/exporting.md.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Sequence
from pathlib import PurePosixPath

from ..formats import gltf as gltf_format
from ..formats import rdmread
from ..rdm import images, rdmgltf
from ..sources.overlay import normalize
from .run import SJob, SMade

MESH_REF = re.compile(r"[\w\-./\\ ]+?\.(?:rdm|gr2)", re.IGNORECASE)
LOD_LEVELS = 10  # a mesh named at any level stands for the chain of up to this many


def _form(job: SJob) -> str:
    return "glb" if "glb" in job.formats else "gltf"


def lod_chain(path: str, exists: Callable[[str], bool]) -> list[str]:
    """The level-of-detail files a mesh named at any level stands for (at most ``LOD_LEVELS``) that ``exists``; the
    file named where none does."""
    from ..models.cfg import configtree  # numpy: the light install exports the plain kinds without it

    return configtree.lod_files(path, exists, is_any_level=True, count=LOD_LEVELS)


def _folder_files(job: SJob, suffix: str) -> list[str]:
    """The files of ``options.anims_folder`` that end in ``suffix``, the exported file left out (the source must
    list a folder: ``under``)."""
    under = getattr(job.source, "under", None)
    if not job.options.anims_folder or under is None:
        return []
    folder = normalize(job.options.anims_folder).rstrip("/") + "/"
    return [path for path in under(folder) if path.endswith(suffix) and path != job.path]


def _moves_only(tracks: set[str], joints: set[str]) -> bool:
    """Whether an animation's keyed tracks all name joints of the mesh (and there is one at least)."""
    return bool(tracks) and tracks <= joints


def _animations(job: SJob, rdm: rdmread.SRdmFile) -> list[rdmgltf.SSource]:
    """The animation files of the folder some entry of which moves only joints of the mesh."""
    joints = {j.name for skeleton in rdm.skeletons for j in skeleton.joints}
    out = []
    for path in _folder_files(job, ".rdm"):
        try:
            found = rdmread.read_rdm(job.source.read(path))
        except (ValueError, rdmread.CRdmReadError):
            continue
        if any(
            _moves_only({track.joint for track in animation.tracks if track.keys}, joints)
            for animation in found.animations
        ):
            out.append(rdmgltf.SSource(PurePosixPath(path).name, found))
    return out


def find_texture(source, path: str, material: str, notes: list[str]) -> rdmgltf.STexture | None:
    """The glTF texture of a material's texture name: the file the files hold for it (as written, else the
    ``_0.dds`` or ``.dds`` of its stem), or None with the reason in ``notes``."""
    path = normalize(path)
    if not path:
        return None
    stem = re.sub(r"\.\w+$", "", path)
    found = next((candidate for candidate in (path, stem + "_0.dds", stem + ".dds") if source.exists(candidate)), "")
    if not found:
        notes.append(f"texture {path} of material {material} is not in the files")
        return None
    try:
        texture, note = images.texture_of(source.read(found), found, material)
    except (ValueError, OSError, KeyError) as exc:
        notes.append(str(exc))
        return None
    notes += [note] if note else []
    return texture


def _textures(job: SJob, sources: list[rdmgltf.SSource], notes: list[str]) -> list[rdmgltf.STexture]:
    out, seen = [], set()
    for source in sources:
        for material in source.rdm.materials:
            path = normalize(material.texture)
            if not path or path in seen:
                continue
            seen.add(path)
            if (texture := find_texture(job.source, path, material.name, notes)) is not None:
                out.append(texture)
    return out


def rdm_files(job: SJob, path: str, stem: str = "") -> tuple[dict[str, bytes], list[str]]:
    """The glTF files (name -> bytes) and notes of one ``.rdm`` game path. ``stem`` names the files other than the
    ``.rdm``'s own (a config's meshes: ``<config>-<mesh>``, so the mesh's own export in the batch keeps its name)."""
    paths = lod_chain(path, job.source.exists) if job.options.has_lods else [path]
    sources = [
        rdmgltf.SSource(PurePosixPath(member_path).name, rdmread.read_rdm(job.source.read(member_path)))
        for member_path in paths
    ]
    if not any(source.rdm.meshes for source in sources):
        return {}, [f"{path}: no mesh (an animation file goes along with the mesh it moves: anims_folder)"]
    animations = _animations(job, sources[0].rdm)
    notes: list[str] = []
    textures = _textures(job, sources, notes) if job.options.has_textures else []
    options = rdmgltf.SOptions(axes=job.options.axes, is_strict=job.options.is_strict)
    builder, more = rdmgltf.export(sources, animations, textures, options)
    suffix = ".glb" if _form(job) == "glb" else ".gltf"
    target = PurePosixPath(path).with_name(stem + suffix) if stem else PurePosixPath(path).with_suffix(suffix)
    files = {member_path.as_posix(): content for member_path, content in builder.files(target, _form(job)).items()}
    return files, notes + more


def _granny_candidates(job: SJob, more: Sequence[str] = ()):
    """(stem, bytes) of the folder's ``.gr2`` files and of ``more`` (a config's animation files) that read."""
    for path in dict.fromkeys([*_folder_files(job, ".gr2"), *more]):
        try:
            yield PurePosixPath(path).stem, job.source.read(path)
        except (OSError, KeyError):
            continue


def _granny_animations(job: SJob, joints: set[str], more: Sequence[str] = ()) -> list:
    """The animations of the folder's ``.gr2`` files and of ``more`` that move the mesh: a track group of them names
    its bones (``grannyrdm.animation_files``; the other groups move the models of other files and are left out)."""
    from ..rdm import grannyrdm

    found = grannyrdm.animation_files(_granny_candidates(job, more), joints)
    return [animation for animation_file in found for animation in animation_file.animations]


def granny_files(
    job: SJob, path: str = "", stem: str = "", more: Sequence[str] = ()
) -> tuple[dict[str, bytes], list[str]]:
    """The glTF files and notes of one ``.gr2`` (``path``, default the job's own): its meshes, skeletons and
    animations, and those of the folder's and ``more`` ``.gr2`` files that move it, through the RDM toolchain, in
    1404's units (1701's divided by 32: one unit a tile). ``stem`` names the files as for ``rdm_files``."""
    from ..formats import grannyanim, grannyread
    from ..rdm import grannygltf

    path = path or job.path
    data = job.data if path == job.path else job.source.read(path)
    joints = {
        bone.name
        for skeleton in grannyanim.read_skeletons(grannyread.CGrannyFile(data).root())
        for bone in skeleton.bones
    }
    units = grannygltf.GAME_UNITS.get(getattr(job.source, "m_game", ""), grannygltf.SGrannyOptions())
    rdm = grannygltf.granny_to_rdm(data, _granny_animations(job, joints, more), units.scale)
    if not rdm.meshes and not rdm.animations:
        return {}, [f"{path}: no mesh and no animation"]
    name = PurePosixPath(path).with_suffix(".rdm").name
    options = rdmgltf.SOptions(axes=job.options.axes, is_strict=job.options.is_strict)
    builder, notes = rdmgltf.export([rdmgltf.SSource(name, rdm)], [], [], options)
    suffix = ".glb" if _form(job) == "glb" else ".gltf"
    target = PurePosixPath(path).with_name(stem + suffix) if stem else PurePosixPath(path).with_suffix(suffix)
    return {member.as_posix(): content for member, content in builder.files(target, _form(job)).items()}, notes


def _gr2_to_rdm(job: SJob, made: SMade) -> None:
    """The ``.rdm`` files of a ``.gr2`` for ``options.rdm_target`` (``rdm.grannyrdm``): the mesh file and an animation
    file for each animation of the file and of the folder's ``.gr2`` files that move only its bones."""
    from ..rdm import grannyrdm

    game = getattr(job.source, "m_game", "")
    options = grannyrdm.SOptions(job.options.rdm_target, game if game in grannyrdm.SOURCE_TILE else "")
    extra = grannyrdm.animation_files(_granny_candidates(job), grannyrdm.bone_names(job.data))
    done = grannyrdm.convert(job.data, PurePosixPath(job.path).stem, options, extra)
    folder = PurePosixPath(job.path).parent
    made.files.update({(folder / name).as_posix(): body for name, body in done.files.items()})
    made.notes += done.notes


def export(job: SJob) -> SMade:
    """glTF of a model file, and the ``.rdm`` files of a Granny ``.gr2`` (the ``rdm`` form)."""
    suffix = PurePosixPath(job.path).suffix.lower()
    made = SMade()
    gltf = bool(job.formats & {"glb", "gltf"})
    try:
        if suffix == ".gr2":
            if gltf:
                made.files, made.notes = granny_files(job)
            if "rdm" in job.formats:
                _gr2_to_rdm(job, made)
        elif not gltf:
            return made  # the rdm form is for Granny files only
        elif suffix == ".rdm":
            made.files, made.notes = rdm_files(job, job.path)
        elif suffix in (".cfg", ".mcf", ".ocf"):
            _config(job, made)
        else:
            made.notes.append(f"no glTF form for {suffix} files")
    except (rdmgltf.CExportError, rdmread.CRdmReadError, gltf_format.CGltfError, ValueError, KeyError) as exc:
        made.notes.append(f"not exported: {exc}")
        made.status = "failed"
    if not made.files and made.status == "written" and not made.notes:
        made.notes.append("nothing to export")
    return made


def _mesh_refs(job: SJob) -> list[str]:
    """The path of every mesh a config names: the file its game loads for the name (``mesh_file``: a
    117 config names the ``.fbx``, the game ships the ``.rdm``), else the name as a path; 1404's configs name Granny
    ``.gr2`` files. A config that does not parse is searched for ``.rdm`` and ``.gr2`` names."""
    from ..models import fileresolve  # numpy, as above
    from ..models.cfg import configtree

    text = job.data.decode("utf-8", "replace")
    try:
        names = [name.get("FileName") for name in configtree.read_tree(text).walk()]
    except ET.ParseError:
        names = [match.group(0).strip() for match in MESH_REF.finditer(text)]
    names = [name for name in names if name and re.search(r"\.(rdm|fbx|gr2)$", name.strip(), re.IGNORECASE)]
    return list(
        dict.fromkeys(
            fileresolve.mesh_file(name, job.source.exists) or normalize(name, should_cut_studio_path=True)
            for name in names
        )
    )


def _granny_has_mesh(job: SJob, path: str) -> bool:
    """Whether a ``.gr2`` holds a mesh (a config names its animation files beside its meshes); one that does not
    read counts as one, so its export says why."""
    from ..formats import grannyread

    try:
        return bool(grannyread.CGrannyFile(job.source.read(path)).root().get("Meshes"))
    except (grannyread.CGrannyError, OSError, KeyError):
        return True


def _config(job: SJob, made: SMade) -> None:
    """Every mesh a config names that the files hold, each as a glTF of its own; a Granny mesh with the
    animations of the config's own ``.gr2`` animation files that move it (1404's configs name both)."""
    named = _mesh_refs(job)
    clips = [
        ref
        for ref in named
        if ref.lower().endswith(".gr2") and job.source.exists(ref) and not _granny_has_mesh(job, ref)
    ]
    refs = [ref for ref in named if ref not in clips]
    exported, skipped = 0, []
    for ref in refs:
        if not job.source.exists(ref):
            skipped.append(ref)
            continue
        stem = f"{PurePosixPath(job.path).stem}-{PurePosixPath(ref).stem}"
        try:
            if ref.lower().endswith(".gr2"):
                files, notes = granny_files(job, ref, stem, clips)
            else:
                files, notes = rdm_files(job, ref, stem)
        except (rdmgltf.CExportError, rdmread.CRdmReadError, ValueError) as exc:
            skipped.append(f"{ref} ({exc})")
            continue
        made.files.update(files)
        made.notes += notes
        exported += bool(files)
    made.notes.append(f"{exported} of {len(refs)} meshes the config names exported as glTF")
    if clips:
        made.notes.append(f"{len(clips)} animation files the config names go with the meshes they move")
    if skipped:
        made.notes.append(
            f"not exported (not in the files, or no mesh): {', '.join(skipped[:8])}"
            + (" ..." if len(skipped) > 8 else "")
        )
