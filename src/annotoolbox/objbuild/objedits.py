"""What the object builder's edits do to an open object, without a window: where a new part goes, the edits that put
it there, the parts another file offers, what the handles grab and what a drawn footprint becomes.

``part_site(object_doc, row)`` finds the part a row stands for, ``insertion(site, node)`` the edits that add a part
next to it, ``grab_target(object_doc, row)`` what the handles take, ``finished_footprint`` what a drawn polygon
does. The window applies the edits (``modelkit.objdoc``) and shows the texts. docs/tool-suite.md section 23.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..infra.i18n import N_, tr
from ..models.cfg import cfgdoc, cfgparts
from ..models.cfg.cfgdoc import SDoc, SEdit, SNode, SPart
from ..othergames import installs
from . import areaedit, handles

OLD_GAMES = installs.keys(lambda game: game.family == installs.OLD)  # their info files are in fixed point


@dataclass(frozen=True)
class SRow:
    """What a row of the object tree stands for: a ``part`` (its path), a ``list`` (the list's path, ``section``) or an
    ``empty`` list the part at ``path`` may hold; ``role`` the file."""

    role: str
    kind: str
    path: str
    section: str = ""


@dataclass(frozen=True)
class SPartSite:
    """The current row, its document, the list node a new part goes into and the part the row is (None for a list)."""

    row: SRow
    document: SDoc
    holder: SNode
    part: SPart | None

    @property
    def section(self) -> str:
        """The list a new part joins: the row's, else the one the part sits in."""
        return self.row.section or (self.part.section if self.part is not None else "")

    @property
    def kinds(self) -> tuple[str, ...]:
        """The kinds of part the list takes (the part's own kind when the list names none)."""
        return cfgparts.kinds_for(self.section) or ((self.part.kind,) if self.part is not None else ())

    @property
    def is_list_missing(self) -> bool:
        """Whether the row is a part that sits in no list: nothing can be added next to it."""
        return self.row.kind == "part" and self.part is not None and not self.part.section


@dataclass(frozen=True)
class SInsertion:
    """The edits that add a part, and the path of the row to select afterwards."""

    edits: list[SEdit]
    select_path: str


def document_of(object_doc, row: SRow | None) -> SDoc | None:
    """The document of the file a row belongs to (None without an object or a row)."""
    return object_doc.document(row.role) if object_doc is not None and row is not None else None


def part_site(object_doc, row: SRow | None) -> SPartSite | None:
    """The site of the current row: None when there is no row, no document or the row's part is gone."""
    document = document_of(object_doc, row)
    if row is None or document is None:
        return None
    part = document.find(row.path)
    if part is None:
        return None
    if row.kind == "part" and part.parent is not None:
        return SPartSite(row, document, part.parent, part)
    return SPartSite(row, document, part.node, None)


def new_node(site: SPartSite, kind: str) -> SNode | None:
    """A new part of ``kind`` for the site's document (None when the file has no part to copy it from)."""
    return cfgparts.new_part(site.document, kind) if kind else None


def insertion(site: SPartSite, node: SNode) -> SInsertion:
    """The edits that add ``node`` after the site's part (or at the end of its list, making the list first when the
    row is an empty one) and the row to select."""
    row, holder, part, section = site.row, site.holder, site.part, site.section
    edits = []
    if row.kind == "empty":
        holder, made = cfgparts.list_node(site.document, holder, section)
        edits.append(made)
    index = (
        len(holder.children)
        if part is None
        else next(i for i, child in enumerate(holder.children) if child is part.node) + 1
    )
    edits.append(cfgdoc.insert(holder, index, [node], tr("objects.add_kind", kind=cfgdoc.kind_of(node))))
    list_path = row.path if row.kind != "part" else row.path.rsplit("/", 1)[0]
    if row.kind == "empty":
        list_path = f"{row.path}/{section}".lstrip("/")
    return SInsertion(edits, f"{list_path}/{index}")


def donor_parts(other: SDoc, kinds: tuple[str, ...]) -> list[SPart]:
    """The parts of another file of the given kinds that can be copied (lists are not)."""
    return [candidate for candidate in other.parts().walk() if candidate.kind in kinds and not candidate.is_list]


def donor_names(choices: list[SPart]) -> list[str]:
    """The line each donor part is offered under: its path and name."""
    return [f"{candidate.path}  {candidate.name}" for candidate in choices]


def copied_node(document: SDoc, donor: SPart) -> SNode:
    """A donor part as a node in the style of ``document`` (its newline kind)."""
    return cfgdoc.restyled(donor.node, document.newline)


def stuck_files(object_doc) -> list[str]:
    """The files read in that cannot be written back byte for byte (the object says they are read only)."""
    return [opened.read for opened in object_doc.m_opened.values() if not opened.document.is_exact]


def restored_files(object_doc) -> str:
    """The files an open object took from the project's saved edits, joined for the status line."""
    return ", ".join(opened.read for role, opened in object_doc.m_opened.items() if role in object_doc.m_restored)


def can_undo_redo(object_doc) -> tuple[bool, bool]:
    """Whether the object's history has a step to undo and one to redo."""
    history = object_doc.m_undo
    return history.m_index > 0, history.m_index < len(history.m_commands)


def grab_target(object_doc, row: SRow | None) -> tuple[areaedit.SArea | None, handles.SPartTarget | None]:
    """What the handles take for the selected row: ``(a polygon of the info file, a part of the config)``, one of
    them or neither (a part of a file that cannot be written back is grabbed by none)."""
    if object_doc is None or row is None or row.kind != "part":
        return None, None
    document = object_doc.document(row.role)
    if document is None or not document.is_exact:
        return None, None
    if row.role == "ifo":
        return areaedit.area_at(document, row.path, object_doc.m_game in OLD_GAMES), None
    if row.role == "cfg":
        return None, handles.part_target(document, row.role, row.path)
    return None, None


@dataclass(frozen=True)
class SFootprint:
    """What a drawn polygon does: a text id to say (or empty) and the edits to apply to the info file (None: apply
    nothing, not even an empty step)."""

    say: str
    edits: list[SEdit] | None


def finished_footprint(object_doc, area: areaedit.SArea | None, points: list[tuple[float, float]]) -> SFootprint:
    """What a footprint drawn with ``points`` does for the open object: replace the selected polygon, add the first
    footprint, or say why it cannot."""
    if object_doc is None:
        return SFootprint("", None)
    document = object_doc.document("ifo")
    if document is None:
        return SFootprint(N_("common.object_no_info_file_draw"), None)
    if area is None and areaedit.has_footprint(document):
        return SFootprint(N_("common.object_footprint_select_draw_again"), None)
    if len(points) < areaedit.MIN_POINTS:
        return SFootprint("", None)
    if area is not None:
        return SFootprint("", areaedit.replace_points(area, points))
    edit = areaedit.new_footprint(document, points, object_doc.m_game in OLD_GAMES)
    return SFootprint("", [edit] if edit is not None else [])
