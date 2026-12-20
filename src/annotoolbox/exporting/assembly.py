"""Several meshes in one glTF, each at its place: an object's parts as a model config lays them out.

``assemble(source, placed, target, options)`` is the entry: every ``SPlaced`` (a mesh file, its 4x4 placement in the
game's space and the textures its materials use) goes through the RDM toolchain (``rdm.rdmgltf``, docs/guides/rdm-gltf.md)
into one document, the file node of each mesh carrying the placement. A mesh that cannot be read or exported is left
out and named in the notes. docs/guides/exporting.md "A config's parts in one glTF".
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..formats import gltf as gltf_format
from ..formats import rdmread
from ..rdm import rdmgltf
from ..rdm.gltfdoc import EXTRAS
from .models import find_texture
from .run import ISource, SMade, SOptions

IDENTITY = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class SPlaced:
    """One mesh of an assembled object: ``name`` (the part's own, for the notes), the game path of its ``.rdm`` or
    ``.gr2``, its place as 16 numbers row by row for column vectors (the translation in each row's last number; the
    game's own space) and ``textures``, the material number and game texture path pairs that replace the ones the
    mesh file names."""

    name: str
    mesh: str
    matrix: tuple[float, ...] = IDENTITY
    textures: tuple[tuple[int, str], ...] = ()


def column_major(matrix: tuple[float, ...], should_mirror: bool) -> list[float]:
    """A placement as glTF's node matrix (column by column). ``should_mirror``: the export mirrors the games' space
    on x, so the placement is turned the same way (``S * M * S`` with ``S`` the mirror)."""
    rows = [list(matrix[4 * row : 4 * row + 4]) for row in range(4)]
    if should_mirror:
        for row in range(4):
            for column in range(4):
                if (row == 0) != (column == 0):
                    rows[row][column] = -rows[row][column]
    return [rows[row][column] for column in range(4) for row in range(4)]


def _read_mesh(source: ISource, path: str, notes: list[str]) -> rdmread.SRdmFile | None:
    """The RDM records of a mesh file (a Granny ``.gr2`` converted to them), None with the reason in ``notes``."""
    try:
        data = source.read(path)
        if path.lower().endswith(".gr2"):
            from ..rdm import grannygltf  # numpy: the light install assembles the plain meshes without it

            units = grannygltf.GAME_UNITS.get(getattr(source, "m_game", ""), grannygltf.SGrannyOptions())
            found = grannygltf.granny_to_rdm(data, [], units.scale)
        else:
            found = rdmread.read_rdm(data)
    except (ValueError, OSError, KeyError) as exc:
        notes.append(f"{path}: not carried ({exc})")
        return None
    if not found.meshes:
        notes.append(f"{path}: not carried (no mesh in it)")
        return None
    return found


def _textures(
    source: ISource, name: str, rdm: rdmread.SRdmFile, item: SPlaced, notes: list[str]
) -> list[rdmgltf.STexture]:
    """The base colour textures of one mesh file's materials, bound to that file's materials alone."""
    replaced = dict(item.textures)
    found = []
    for number, material in enumerate(rdm.materials):
        texture = find_texture(source, replaced.get(number) or material.texture, material.name, notes)
        if texture is not None:
            found.append(dataclasses.replace(texture, file=name))
    return found


def _export(sources: list[rdmgltf.SSource], textures: list, options: rdmgltf.SOptions, by_name: dict, notes: list[str]):
    """The toolchain's export of ``sources``; a source it refuses (the message starts with its name) is dropped with a
    note and the rest goes on. None when none is left."""
    while sources:
        try:
            return rdmgltf.export(sources, [], textures, options)
        except rdmgltf.CExportError as exc:
            bad = next((candidate for candidate in sources if str(exc).startswith(candidate.name)), None)
            if bad is None:
                raise
            notes.append(f"{by_name[bad.name].mesh}: not carried ({exc})")
            sources.remove(bad)
            textures[:] = [texture for texture in textures if texture.file != bad.name]
    return None


def _place(builder: gltf_format.CBuilder, by_name: dict[str, SPlaced], should_mirror: bool) -> None:
    """Put each placement on its mesh file's node (the file node, or the mesh and joint roots of a lone file)."""
    nodes = builder.m_doc.get("nodes", [])
    for root in builder.m_doc["scenes"][0]["nodes"]:
        node = nodes[root]
        item = by_name.get(node.get("extras", {}).get(EXTRAS, {}).get("file"))
        if item is None:
            continue
        matrix = column_major(item.matrix, should_mirror)
        if matrix != list(IDENTITY):
            node["matrix"] = matrix
        if len(by_name) > 1:
            node["name"] = f"{item.name} ({PurePosixPath(item.mesh).name})"


def assemble(
    source: ISource,
    placed: list[SPlaced],
    target: str,
    options: SOptions | None = None,
    say: Callable[[str], None] | None = None,
) -> SMade:
    """One glTF of ``placed`` as ``target`` (a game-relative name; ``.glb`` is binary, any other a ``.gltf`` with its
    ``.bin``): the files and the notes of what could not be carried. ``say`` is told each mesh before it is read (it
    may raise to stop the run). A mesh placed twice is written twice."""
    options = options or SOptions()
    made = SMade()
    sources, textures, by_name = [], [], {}
    for index, item in enumerate(placed):
        if say is not None:
            say(item.mesh)
        rdm = _read_mesh(source, item.mesh, made.notes)
        if rdm is None:
            continue
        name = f"{index:03d}-{PurePosixPath(item.mesh).stem}.rdm"
        sources.append(rdmgltf.SSource(name, rdm))
        by_name[name] = item
        if options.has_textures:
            textures += _textures(source, name, rdm, item, made.notes)
    toolchain = rdmgltf.SOptions(axes=options.axes, is_strict=options.is_strict)
    try:
        exported = _export(sources, textures, toolchain, by_name, made.notes)
    except (rdmgltf.CExportError, gltf_format.CGltfError, ValueError) as exc:
        made.notes.append(f"not exported: {exc}")
        made.status = "failed"
        return made
    if exported is None:
        made.notes.append("no mesh to export")
        made.status = "failed"
        return made
    builder, more = exported
    _place(builder, {candidate.name: by_name[candidate.name] for candidate in sources}, toolchain.mirror)
    made.notes += list(dict.fromkeys(more))
    form = "glb" if target.lower().endswith(".glb") else "gltf"
    made.files = {path.as_posix(): body for path, body in builder.files(Path(target), form).items()}
    made.notes = list(dict.fromkeys(made.notes))
    return made
