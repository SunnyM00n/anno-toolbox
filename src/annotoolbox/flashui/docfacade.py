"""A UI movie open in the UI tools' neutral view: ``CFlashDocument`` is ``uimodel.IUiDocument`` over ``CMovieDoc``.

``tree()`` is the movie's rows (ids are the child positions from the root), ``properties(node)`` the values its property
panel shows, and ``apply(edit)`` makes a text, image, font or placement edit through the movie, which keeps the edit
file's list and the undo stack in step. A timeline's frame labels are states, its animated depths tracks and the code's
data fields and events slots (``firestates``).
"""

from __future__ import annotations

from ..formats import feuedit
from ..suite.document.undo import SCommand
from ..uimodel import sources
from ..uimodel.edit import EEditOp, SEdit
from ..uimodel.evidence import EEvidence, SEvidence, SProvenance
from ..uimodel.records import SDataSlot, SNode, SProperty, SState, STrack
from ..uimodel.roles import ERole
from ..uimodel.values import EUnit, EValueKind
from . import firestates
from .uidoc import CMovieDoc
from .uidoc import SNode as SRow

ROLES = {"movie": ERole.SCENE_ROOT, "timeline": ERole.LAYOUT_GROUP, "group": ERole.LAYOUT_GROUP,
         "image": ERole.PLAIN_IMAGE, "icon": ERole.PLAIN_IMAGE}  # fmt: skip
EDITS = frozenset({EEditOp.SET_PROPERTY, EEditOp.MOVE})
TWIPS = 20  # a placement's position is stored in twentieths of a pixel
# (row kind, property) -> the edit op and the value's key that change it
EDITABLE = {
    ("text", "text"): ("text", "text"),
    ("image", "path"): ("image", "path"),
    ("font", "file"): ("font", "file"),
}


def _kind_of(value: object) -> EValueKind:
    if isinstance(value, bool):
        return EValueKind.BOOL
    if isinstance(value, (int, float)):
        return EValueKind.NUMBER
    if isinstance(value, tuple):
        return EValueKind.VECTOR
    return EValueKind.TEXT


class CFlashDocument:
    """The editing view of one movie (``source`` is the key of the Flash UI source)."""

    source = sources.FLASH

    def __init__(self, doc: CMovieDoc) -> None:
        self.m_doc = doc
        self.history = doc.m_history
        self._m_rows: tuple[tuple[int, int], dict[str, SRow]] | None = None

    def _rows(self) -> dict[str, SRow]:
        """Every row of the tree by its id, made again only when the history moved."""
        version = self.history.version()
        if self._m_rows is not None and self._m_rows[0] == version:
            return self._m_rows[1]
        found: dict[str, SRow] = {}

        def visit(row: SRow, row_id: str) -> None:
            found[row_id] = row
            for i, child in enumerate(row.children):
                visit(child, f"{row_id}/{i}")

        visit(self.m_doc.tree(), "0")
        self._m_rows = (version, found)
        return found

    def row(self, node: SNode) -> SRow:
        """The movie's own row a node of ``tree()`` stands for (a page that edits more than the view offers)."""
        return self._row(node.id)

    def _row(self, node_id: str) -> SRow:
        row = self._rows().get(node_id)
        if row is None:
            raise ValueError(f"no element {node_id!r} in {self.m_doc.m_path}")
        return row

    def tree(self) -> SNode:
        """The movie's rows, the stage and its placements first."""

        def make(row: SRow, row_id: str) -> SNode:
            children = tuple(make(child, f"{row_id}/{i}") for i, child in enumerate(row.children))
            return SNode(row_id, ROLES.get(row.kind, ERole.OTHER), row.kind, row.label, children,
                         SProvenance(self.source, self.m_doc.m_path, row_id))  # fmt: skip

        return make(self.m_doc.tree(), "0")

    def properties(self, node: SNode) -> tuple[SProperty, ...]:
        """The values the property panel shows for a row; a text, an image path, a font file and a placement's
        position can be changed."""
        row = self._row(node.id)
        found = []
        for key, value in self.m_doc.properties(row).items():
            is_editable = (row.kind, key) in EDITABLE or (row.kind == "place" and key in ("x", "y"))
            unit = EUnit.REFERENCE_PX if row.kind == "place" and key in ("x", "y") else EUnit.NONE
            found.append(
                SProperty(key, _kind_of(value), value, unit=unit, is_editable=is_editable, source_key=key,
                          evidence=SEvidence(EEvidence.FILE, self.m_doc.m_path))
            )  # fmt: skip
        return tuple(found)

    def _frames(self, node: SNode):
        row = self._row(node.id)
        return firestates.timeline_of(self.m_doc.m_movie, self.m_doc.m_defs, row.kind, row.key)

    def states(self, node: SNode) -> tuple[SState, ...]:
        """The frame labels of a timeline (the stage, a sprite or a placement of one) as named states."""
        return firestates.label_states(self._frames(node))

    def tracks(self, node: SNode) -> tuple[STrack, ...]:
        """The depths of a timeline whose position or alpha changes between its frames."""
        return firestates.depth_tracks(node.id, self._frames(node), self.m_doc.m_movie.rate)

    def slots(self) -> tuple[SDataSlot, ...]:
        """The data fields the screens take and the events they raise or listen to, read from the movie's code."""
        return firestates.code_slots(self.m_doc.m_movie)

    def capabilities(self) -> frozenset[EEditOp]:
        return EDITS

    def apply(self, edit: SEdit) -> SCommand:
        """Make ``edit`` on the movie; the command is the one the movie pushed."""
        if edit.op not in EDITS:
            raise ValueError(f"{edit.op.value} is not supported")
        row = self._row(edit.node_id)
        before = self.history.top()
        if edit.op is EEditOp.SET_PROPERTY and self.m_doc.properties(row).get(edit.key) == edit.value:
            raise ValueError(f"{edit.key} is already {edit.value!r}: changed nothing")
        if edit.op is EEditOp.SET_PROPERTY and row.kind == "place" and edit.key in ("x", "y"):
            self._move(row, edit.key, edit.value)
        elif edit.op is EEditOp.SET_PROPERTY:
            made = EDITABLE.get((row.kind, edit.key))
            if made is None:
                raise ValueError(f"{row.kind} {edit.key!r} is not changed through the edit file")
            self.m_doc.edit(feuedit.SEdit(made[0], row.key[0], {made[1]: edit.value}))
        else:
            x, y = edit.numbers(2)
            self._place(row, x, y)
        pushed = self.history.top()
        if pushed is None or pushed is before:
            raise ValueError(f"{edit.op.value} changed nothing")
        self._m_rows = None
        return pushed

    def _move(self, row: SRow, key: str, value: object) -> None:
        """A placement's ``x`` or ``y`` is set: the move edit with the other coordinate as it is."""
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"{key}: a number is expected")
        shown = self.m_doc.properties(row)
        x, y = float(shown["x"]), float(shown["y"])
        self._place(row, float(value) if key == "x" else x, float(value) if key == "y" else y)

    def _place(self, row: SRow, x: float, y: float) -> None:
        if row.kind != "place":
            raise ValueError("only a placement moves")
        owner, index = row.key
        self.m_doc.edit(feuedit.SEdit("move", index, {"sprite": owner, "x": round(x * TWIPS), "y": round(y * TWIPS)}))
