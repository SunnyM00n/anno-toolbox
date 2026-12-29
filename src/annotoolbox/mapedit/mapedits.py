"""What the map editor does to an open map and its project, without Qt: the three difficulties written, the files a
save keeps, the GUIDs a new map may take, a map grown, a complex copied from another map, and whether unkept edits
would be lost.

The window (``mapwindow``) reads its dialogs, calls these functions (the slow ones off its thread) and shows the
answer. Tests: ``tests/mapedit/test_mapedits.py``. docs/apps/map-editor.md is the user's guide.
"""

from __future__ import annotations

from collections.abc import Callable

from ..gamedata.maptemplates import KIND_FIXED, KIND_SLOT, SElement
from ..infra.i18n import tr
from ..mapdata import pool
from ..suite import carry
from ..suite.project import project as suite_project
from . import grow, mapmod, projectpart, rules, variants
from .mapdoc import CMapDoc

VARIANTS_KEPT = "#levels"  # the project files the three difficulties of a map made, kept apart from the map's own
FIELD_OF_GAME = {"anno117": "MineSlotActivation", "anno1800": "MineSlotMapping"}  # a template's mine slot field
GRID = 8  # a placed complex lies on 8 tiles, as vanilla does


def map_name(path: str) -> str:
    """The file name of a map without its folder and suffix."""
    return path.rsplit("/", 1)[-1].rsplit(".", 1)[0]


# GUIDs of new maps
def new_guids(project: suite_project.CProject, names: list[str]) -> dict[str, int]:
    """The GUIDs offered for new maps: each its earlier one, else the highest free ones of the project's range."""
    kept = mapmod.read_guids(project.folder / projectpart.EDITS.edits)
    taken, out = mapmod.taken_guids(project), {}
    for name in names:
        out[name] = mapmod.suggest_guid(project.guid_range, taken | set(out.values()), name, kept)
    return out


def claim_guids(project: suite_project.CProject, picked: dict[str, int]) -> str:
    """Why the new maps may not take their GUIDs ("" when they may, and then each is kept in the project so a build
    names the map the same way); two maps with one GUID are refused too."""
    folder = project.folder / projectpart.EDITS.edits
    try:
        kept, taken = mapmod.read_guids(folder), mapmod.taken_guids(project)
    except carry.CProjectFileError as exc:  # a file that does not read: no GUID is passed as free
        return str(exc)
    if len(set(picked.values())) < len(picked):
        return tr("maps.two_new_maps_cannot_share")
    for name, guid in picked.items():
        if problem := mapmod.guid_problem(guid, project.guid_range, taken, kept, name):
            return problem
    try:
        for name, guid in picked.items():
            mapmod.keep_guid(folder, name, guid)
    except carry.CProjectFileError as exc:
        return str(exc)
    return ""


def new_map_name(path: str) -> str:
    """The name a map saved as a new one is offered: its own, ``_edited``."""
    return map_name(path) + "_edited"


# the three difficulties
def variants_base(path: str) -> str:
    """The name the three difficulties of the map at ``path`` share: its own without ``_medium``."""
    return map_name(path).replace("_medium", "")


def variants_offer(doc: CMapDoc, project: suite_project.CProject) -> tuple[str, dict[str, int], bool]:
    """(the shared name, the GUID offered per level, whether the game has the easy and hard maps already)."""
    base = variants_base(doc.m_path)
    offered = new_guids(project, [f"{base}_{level.key}" for level in variants.LEVELS])
    siblings = all(doc.m_tree.exists(variants.sibling(doc.m_path, key) or "-") for key in ("easy", "hard"))  # type: ignore[attr-defined]
    return base, {level.key: offered[f"{base}_{level.key}"] for level in variants.LEVELS}, siblings


class CVariantRun:
    """The three difficulties of ``doc`` as files: ``files()`` makes them (off the window's thread), ``problems()``
    then lists what the checks found in each level."""

    def __init__(self, doc: CMapDoc, project: suite_project.CProject, picked: tuple[bool, str, dict[str, int]]) -> None:
        is_as_new, name, self.m_guids = picked
        self.m_doc = doc
        self.m_choice = mapmod.SChoice(is_as_new, name, 0, project.mod_id)
        self.m_found: dict[str, list[rules.SFinding]] = {}

    def files(self) -> dict[str, bytes]:
        files, findings = mapmod.variant_files(self.m_doc, self.m_choice, self.m_guids)
        self.m_found.update(findings)
        return files

    def problems(self) -> list[str]:
        titles = {level.key: level.title for level in variants.LEVELS}
        return [f"{tr(titles[level])}: {finding.text}" for level, found in self.m_found.items() for finding in found]


def new_variant_guids(picked: tuple[bool, str, dict[str, int]]) -> dict[str, int]:
    """The GUIDs a dialog's ``picked`` values ask for, by the new maps' names (none when the maps are not new)."""
    is_as_new, name, guids = picked
    return {f"{name}_{key}": guid for key, guid in guids.items()} if is_as_new else {}


# keeping and writing
def kept_slot(doc: CMapDoc, project: suite_project.CProject, kept_key: str) -> tuple[str, str, str]:
    """The key of what a keep made, so the next one removes what it lacks: a path is the same in every game and project."""
    return doc.m_game, str(project), kept_key


def keep_files(
    doc: CMapDoc,
    project: suite_project.CProject,
    files_of: Callable[[], dict[str, bytes]],
    earlier: set[str],
    opened: suite_project.SOpened | None = None,
) -> dict[str, bytes]:
    """Make the files with ``files_of()`` and keep them in the project (``map-edits``); what an ``earlier`` keep made
    and this one lacks goes, but a file the project held before the session is put back as it was (``opened`` is the
    window's record of those copies). The growth's report is kept beside them."""
    files = files_of()
    report = doc.m_grown.report.to_json() if doc.m_grown else ""
    projectpart.save(project, doc.m_game, files, earlier, report, opened)
    return files


def save_files(doc: CMapDoc, choice: mapmod.SChoice) -> dict[str, bytes]:
    """The files a save keeps: none for a map nothing was done to (so an earlier save's files go)."""
    return mapmod.map_files(doc, choice) if (doc.changed() or choice.is_as_new) else {}


def mod_id_of(doc: CMapDoc, choice: mapmod.SChoice) -> str:
    """The id of the mod a map is written as in a folder: the new map's, else one made of the map's name."""
    return choice.mod_id if choice.is_as_new else "map-" + map_name(doc.m_path).replace("_", "-")


def has_unkept_edits(doc: CMapDoc | None, saved: bytes | None) -> bool:
    """Whether leaving ``doc`` would lose edits: it has steps and differs from the map as last kept (``saved``)."""
    return doc is not None and bool(doc.m_undos) and (saved is None or doc.render() != saved)


# growing
def grow_work(doc: CMapDoc, sides: tuple[int, int, int, int], should_widen: bool):
    """The map grown by ``sides``; a template's scripts that name the map are found first (reads the game's files:
    off the window's thread)."""
    scripts = {}
    if doc.is_template:
        asset = doc.m_maps.asset_of(doc.m_path)
        names = [map_name(doc.m_path), str(asset.guid) if asset else ""]
        scripts = grow.scripts_naming(doc.m_tree, names)
    return doc.grow(sides, should_widen, scripts)


# elements
def element_values(element: SElement, values: dict) -> dict:
    """``values`` as the element stores them: the size box shows a fixed island's own class, only a slot stores one."""
    return values if element.kind == KIND_SLOT else {key: value for key, value in values.items() if key != "size"}


def is_new_island_file(element: SElement, values: dict) -> bool:
    """Whether ``values`` swap a fixed island's file (its grid must be read before the edit)."""
    return element.kind == KIND_FIXED and values.get("MapFilePath", element.MapFilePath) != element.MapFilePath


def details_field(doc: CMapDoc) -> str:
    """The name of the field that holds a fixed island's mine slots in this map's game."""
    return doc.m_record.mine_field or FIELD_OF_GAME[doc.m_game]  # type: ignore[attr-defined]


def has_details(doc: CMapDoc, index: int | None) -> bool:
    """Whether element ``index`` is a fixed island of a template: the only one with mine slots and areas."""
    return index is not None and doc.elements[index].kind == KIND_FIXED and doc.is_template


def island_slots_of(doc: CMapDoc, element: SElement):
    """The slot objects of a fixed island (read from the game's files: off the window's thread)."""
    return pool.island_slots(doc.m_tree, element.MapFilePath, doc.m_maps.m_slot_assets)


def complex_labels(other: CMapDoc, groups: list[list[int]]) -> list[str]:
    """One line per complex of ``other``: how many islands it has and where its first lies."""
    return [
        tr("maps.count_islands_x_z", count=len(group), x=other.elements[group[0]].x, z=other.elements[group[0]].z)
        for group in groups
    ]


def complex_copy(doc: CMapDoc, other: CMapDoc, group: list[int], centre: tuple[float, float]) -> list[SElement]:
    """Copies of a complex of ``other`` moved so its north-west corner lies at ``centre`` (on the grid); the island
    files they name are taken into ``doc`` on the way."""
    chosen = [other.elements[i].copy() for i in group]
    x0, z0 = min(element.x for element in chosen), min(element.z for element in chosen)
    cx, cz = centre
    for element in chosen:
        element.x, element.z = element.x - x0 + int(cx) // GRID * GRID, element.z - z0 + int(cz) // GRID * GRID
        key = element.MapFilePath.replace("\\", "/").lower()  # as ``CMapDoc.info`` looks it up
        doc.m_extra_files.setdefault(key, other.info(element.MapFilePath))
    return chosen
