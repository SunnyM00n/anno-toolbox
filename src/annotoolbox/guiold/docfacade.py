"""An old-interface dialog open in the UI tools' neutral view: ``COldDocument`` is ``uimodel.IUiDocument`` over a dialog
and the edit of it (``guiedit2070.SGuiEdit``).

``tree()`` is the dialog's widgets, ``properties(node)`` their properties as the game's files give them with the edit's
changes on top, and ``apply(edit)`` records a property change or the hiding of a widget in the ``SGuiEdit`` (the file
``gui-edits/anno2070.json`` is its text; ``guiwrite2070`` is what turns it into dialogs). The game's own files are
never changed. docs/ui/source-layers.md, "The three levels"; docs/ui/old-gui-writer.md.
"""

from __future__ import annotations

from ..suite.document.undo import CUndoStack, SCommand
from ..uimodel import sources
from ..uimodel.edit import EEditOp, SEdit
from ..uimodel.evidence import EEvidence, SEvidence, SProvenance
from ..uimodel.records import SDataSlot, SNode, SProperty, SState, STrack
from ..uimodel.roles import ERole
from ..uimodel.values import EValueKind
from .files import COldGui
from .gui2070 import SWidget
from .guiedit2070 import NEVER_SET, PROPERTY_NAME, SChange, SGuiEdit, SHiding

ROLES = {
    "FRAME": ERole.SCENE_ROOT, "PANEL": ERole.FRAME_PANEL, "BUTTON": ERole.BUTTON_CORE,
    "TEXTFIELD": ERole.TEXT_FIELD, "SLIDER": ERole.SLIDER, "PROGRESSBAR": ERole.PROGRESS_BAR,
    "COMBOBOX": ERole.COMBO_BOX, "PICTUREBOX": ERole.PLAIN_IMAGE, "SCROLLBOX": ERole.SCROLL_PANEL,
    "BOXLAYOUT": ERole.LAYOUT_GROUP, "CARDLAYOUT": ERole.LAYOUT_GROUP, "TILELAYOUT": ERole.LAYOUT_GROUP,
    "VIDEOPANEL": ERole.VIDEO_OVER_UI, "DRAG": ERole.BUTTON_DRAGGABLE,
}  # fmt: skip
EDITS = frozenset({EEditOp.SET_PROPERTY, EEditOp.REMOVE})


def _kind_of(value: object) -> EValueKind:
    """A plain number is a number, a text a text; what is left (a pair, a box) is a vector."""
    if isinstance(value, bool):
        return EValueKind.BOOL
    if isinstance(value, (int, float)):
        return EValueKind.NUMBER
    return EValueKind.TEXT if isinstance(value, str) else EValueKind.VECTOR


def _drop(items: list, item: object) -> None:
    """Take ``item`` out of ``items`` by identity: ``list.remove`` takes the first equal one, and two changes that set
    the same value are equal."""
    for position, held in enumerate(items):
        if held is item:
            del items[position]
            return


class COldDocument:
    """The editing view of one dialog (``source`` is the key of the old-interface source); ``edit`` is the
    ``SGuiEdit`` the changes are recorded in, the caller's own."""

    source = sources.OLD

    def __init__(self, files: COldGui, path: str, edit: SGuiEdit | None = None) -> None:
        self.m_files, self.m_path = files, path
        self.m_edit = edit if edit is not None else SGuiEdit()
        self.history = CUndoStack()
        self._m_walked: tuple[int, dict[str, tuple[SWidget, tuple[str, ...]]]] | None = None

    def _dialog(self) -> SWidget:
        return self.m_files.dialog(self.m_path)

    @staticmethod
    def _id(widget: SWidget, parents: tuple[str, ...]) -> str:
        return str(widget.uid) if widget.uid else "/".join((*parents, widget.path_id))

    def _walk(self) -> dict[str, tuple[SWidget, tuple[str, ...]]]:
        """Every widget by its id with the PATHIDs from the root down to it, made once for a dialog."""
        dialog = self._dialog()
        if self._m_walked is not None and self._m_walked[0] == id(dialog):
            return self._m_walked[1]
        found: dict[str, tuple[SWidget, tuple[str, ...]]] = {}

        def visit(widget: SWidget, parents: tuple[str, ...]) -> None:
            found.setdefault(self._id(widget, parents), (widget, (*parents, widget.path_id)))
            for child in widget.children:
                visit(child, (*parents, widget.path_id))

        visit(dialog, ())
        self._m_walked = (id(dialog), found)
        return found

    def _found(self, node_id: str) -> tuple[SWidget, tuple[str, ...]]:
        found = self._walk().get(node_id)
        if found is None:
            raise ValueError(f"no widget {node_id!r} in {self.m_path}")
        return found

    def tree(self) -> SNode:
        """The dialog's widgets; a widget the file gives no ``UNIQUEID`` is named by the PATHIDs down to it."""

        def make(widget: SWidget, parents: tuple[str, ...]) -> SNode:
            below = (*parents, widget.path_id)
            return SNode(self._id(widget, parents), ROLES.get(widget.kind, ERole.OTHER), widget.kind, widget.path_id,
                         tuple(make(child, below) for child in widget.children),
                         SProvenance(self.source, self.m_path, str(widget.uid or "")))  # fmt: skip

        return make(self._dialog(), ())

    def _changed(self, widget: SWidget) -> dict:
        """The properties the edit sets on a widget, together."""
        merged: dict = {}
        for change in self.m_edit.changes:
            if change.file == self.m_path and change.uid == widget.uid:
                merged.update(change.props)
        return merged

    def properties(self, node: SNode) -> tuple[SProperty, ...]:
        """The widget's properties with the edit's changes on top; a text one can be changed."""
        widget, _chain = self._found(node.id)
        values = {**widget.props, **self._changed(widget)}
        return tuple(
            SProperty(name, _kind_of(value), value,
                      is_editable=isinstance(value, str) and name not in NEVER_SET and widget.uid is not None,
                      source_key=name, evidence=SEvidence(EEvidence.FILE, self.m_path))
            for name, value in values.items()
        )  # fmt: skip

    def states(self, node: SNode) -> tuple[SState, ...]:
        """The looks of a widget's states are in its background, not read into the neutral view yet."""
        return ()

    def tracks(self, node: SNode) -> tuple[STrack, ...]:
        """The effects and sequences are not read into the neutral view yet."""
        return ()

    def slots(self) -> tuple[SDataSlot, ...]:
        """The fill plans are not read into the neutral view yet."""
        return ()

    def capabilities(self) -> frozenset[EEditOp]:
        return EDITS

    def apply(self, edit: SEdit) -> SCommand:
        """Record ``edit`` in the ``SGuiEdit`` and put its command on ``history``."""
        if edit.op not in EDITS:
            raise ValueError(f"{edit.op.value} is not supported")
        widget, chain = self._found(edit.node_id)
        if widget.uid is None:
            raise ValueError(f"{edit.node_id}: a widget without a UNIQUEID cannot be edited")
        if edit.op is EEditOp.SET_PROPERTY:
            command = self._set(widget, chain, edit)
        else:
            command = self._hide(widget, chain)
        self.history.push(command)
        return command

    def _set(self, widget: SWidget, chain: tuple[str, ...], edit: SEdit) -> SCommand:
        if not PROPERTY_NAME.fullmatch(edit.key) or edit.key in NEVER_SET:
            raise ValueError(f"{edit.key!r} is not a property that is changed")
        if isinstance(widget.props.get(edit.key), dict) or not isinstance(edit.value, (str, int, float)):
            raise ValueError(f"{edit.key}: a text or a number is expected")
        shown = {**widget.props, **self._changed(widget)}.get(edit.key)
        if shown is not None and str(shown) == str(edit.value):
            raise ValueError(f"{edit.key} is already {edit.value}: changed nothing")
        change = SChange(self.m_path, widget.uid or 0, {edit.key: str(edit.value)}, "/".join(chain))
        changes = self.m_edit.changes
        changes.append(change)
        return SCommand(f"set {edit.key}", lambda: _drop(changes, change), lambda: changes.append(change))

    def _hide(self, widget: SWidget, chain: tuple[str, ...]) -> SCommand:
        hidden = self.m_edit.hidden
        if any(held.file == self.m_path and held.uid == widget.uid for held in hidden):
            raise ValueError(f"{widget.path_id} is already hidden: changed nothing")
        hiding = SHiding(self.m_path, widget.uid or 0, "/".join(chain))
        hidden.append(hiding)
        return SCommand(f"hide {widget.path_id}", lambda: _drop(hidden, hiding), lambda: hidden.append(hiding))
