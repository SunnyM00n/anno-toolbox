"""A Phoenix file open in the UI tools' neutral view: ``CPhoenixDocument`` is ``uimodel.IUiDocument`` over ``CUiDoc``.

``tree()`` gives the file's elements, ``properties(node)`` the fields the file stores for one, ``tracks(node)`` the
animations' tracks (on the file's root), and ``apply(edit)`` makes a property edit, a move, a rename, a removal or a key
edit through the document, which puts the command on its undo stack. The facade owns no state of its own: the document
is the truth. docs/ui/source-layers.md, "The three levels".
"""

from __future__ import annotations

from ..formats import phoenixfields
from ..suite.document.undo import SCommand
from ..uimodel import sources
from ..uimodel.edit import EEditOp, SEdit
from ..uimodel.evidence import EEvidence, SEvidence, SProvenance
from ..uimodel.records import SDataSlot, SKey, SNode, SProperty, SState, STrack
from ..uimodel.roles import ERole
from ..uimodel.values import EValueKind
from . import animations, elements
from .uidoc import CUiDoc

ROOT_ID = "template"  # the file's own root has no GUID of its own to name it by
ROLES = {"template": ERole.SCENE_ROOT, "image": ERole.PLAIN_IMAGE, "group": ERole.LAYOUT_GROUP}
KINDS = {
    phoenixfields.BOOL: EValueKind.BOOL, phoenixfields.ENUM: EValueKind.ENUM, phoenixfields.STRING: EValueKind.TEXT,
    phoenixfields.ID: EValueKind.REFERENCE, phoenixfields.VEC2: EValueKind.VECTOR, phoenixfields.VEC3: EValueKind.VECTOR,
    phoenixfields.VEC4: EValueKind.VECTOR, phoenixfields.FLOAT: EValueKind.NUMBER, phoenixfields.I32: EValueKind.NUMBER,
    phoenixfields.U8: EValueKind.NUMBER, phoenixfields.U16: EValueKind.NUMBER, phoenixfields.U32: EValueKind.NUMBER,
    phoenixfields.I64: EValueKind.NUMBER, phoenixfields.U64: EValueKind.NUMBER, phoenixfields.KEY: EValueKind.NUMBER,
    **dict.fromkeys(phoenixfields.REFS, EValueKind.REFERENCE),
}  # fmt: skip
EDITS = frozenset({EEditOp.SET_PROPERTY, EEditOp.MOVE, EEditOp.RENAME, EEditOp.REMOVE, EEditOp.SET_KEY})
KEY_EPSILON_S = 1e-6  # two key times this close are one key


class _CIndex:
    """One version of the tree: its elements by id, and the records of ``tree()``, made once (ids below)."""

    def __init__(self, top: elements.SElement, key: str) -> None:
        self.by_id: dict[str, elements.SElement] = {}
        self.m_key = key
        self.record = self._assign(top, ROOT_ID, False)

    def _assign(self, element: elements.SElement, node_id: str, in_group: bool) -> SNode:
        self.by_id[node_id] = element
        below = in_group or element.kind == "group"
        children = []
        for position, child in enumerate(element.children):
            # a group's children are the group template's own instances, shown again under each use of it: their
            # GUIDs repeat, so inside a group an id is the path; an element without a GUID is named by its position
            token = child.guid or str(position)
            if below or not child.guid or child.guid in self.by_id:
                children.append(self._assign(child, f"{node_id}/{token}", below))
            else:
                children.append(self._assign(child, child.guid, below))
        return SNode(
            node_id, ROLES.get(element.kind, ERole.OTHER), element.kind, element.name, tuple(children),
            SProvenance(sources.PHOENIX, self.m_key, node_id),
        )  # fmt: skip


class CPhoenixDocument:
    """The editing view of one Phoenix file (``source`` is the key of the Phoenix UI source)."""

    source = sources.PHOENIX

    def __init__(self, doc: CUiDoc) -> None:
        self.m_doc = doc
        self.history = doc.m_undo
        self._m_index: tuple[tuple[int, int], _CIndex] | None = None

    def _indexed(self) -> _CIndex:
        """The tree's ids, made again only when the history moved."""
        version = self.history.version()
        if self._m_index is None or self._m_index[0] != version:
            top = elements.tree(self.m_doc.m_root, self.m_doc.m_files.names_of(self.m_doc.m_root))
            self._m_index = (version, _CIndex(top, self.m_doc.m_key))
        return self._m_index[1]

    def _element(self, node_id: str) -> elements.SElement:
        found = self._indexed().by_id.get(node_id)
        if found is None:
            raise ValueError(f"no element {node_id!r} in {self.m_doc.m_key}")
        return found

    def tree(self) -> SNode:
        """The file's elements, the template first."""
        return self._indexed().record

    def properties(self, node: SNode) -> tuple[SProperty, ...]:
        """The plain fields the file stores for an element, typed; the others are not shown."""
        found = []
        for field in phoenixfields.fields_of(self._element(node.id).node):
            kind = KINDS.get(field.code)
            if not field.is_present or kind is None:
                continue
            found.append(
                SProperty(field.name, kind, field.value, is_editable=field.editable, source_key=field.schema["hash"],
                          evidence=SEvidence(EEvidence.FILE, self.m_doc.m_key))
            )  # fmt: skip
        return tuple(found)

    def states(self, node: SNode) -> tuple[SState, ...]:
        """Phoenix files keep no states of an element: what differs is an animation or a binding."""
        return ()

    def tracks(self, node: SNode) -> tuple[STrack, ...]:
        """The animations' tracks, on the file's root: ``property_key`` is the track's end index."""
        if node.id != ROOT_ID:
            return ()
        return tuple(
            STrack(
                node.id, str(track.end),
                tuple(SKey(key.time, key.value, animations.interpolator_name(key.interpolator)) for key in track.keys),
            )
            for animation in animations.read(self.m_doc.m_root)
            for track in animation.tracks
            if not track.is_event
        )  # fmt: skip

    def slots(self) -> tuple[SDataSlot, ...]:
        """The data slots of a Phoenix file are the binding graph's (not read into the neutral view yet)."""
        return ()

    def capabilities(self) -> frozenset[EEditOp]:
        return EDITS

    def apply(self, edit: SEdit) -> SCommand:
        """Make ``edit`` through the document; the command is the one it pushed."""
        if edit.op not in EDITS:
            raise ValueError(f"{edit.op.value} is not supported")
        before = self.history.top()
        self._run(edit)
        pushed = self.history.top()
        if pushed is None or pushed is before:  # not the index: a full stack drops its oldest and keeps it
            raise ValueError(f"{edit.op.value} changed nothing")
        return pushed

    def _run(self, edit: SEdit) -> None:
        doc = self.m_doc
        if edit.op is EEditOp.SET_KEY:
            self._set_key(edit)
            return
        element = self._element(edit.node_id)
        if edit.op is EEditOp.SET_PROPERTY:
            new = tuple(edit.value) if isinstance(edit.value, list) else edit.value
            if phoenixfields.get(element.node, edit.key) == new:
                return  # the value the field has: nothing to set, so nothing is pushed
            doc.set_field(element.node, edit.key, edit.value)
        elif edit.op is EEditOp.MOVE:
            x, y, z = edit.numbers(3)
            doc.move(element.node, (x, y, z))
        elif edit.op is EEditOp.RENAME:
            doc.rename(element.node, str(edit.value))
        else:
            doc.remove(element)

    def _set_key(self, edit: SEdit) -> None:
        """The key of the track ``edit.key`` at time ``edit.index``: its value changed, or a new key there."""
        track = next(
            (track for animation in animations.read(self.m_doc.m_root) for track in animation.tracks
             if str(track.end) == edit.key and not track.is_event),
            None,
        )  # fmt: skip
        if track is None or track.node is None:
            raise ValueError(f"no track {edit.key!r}")
        key = next((key for key in track.keys if abs(key.time - edit.index) < KEY_EPSILON_S), None)
        if key is None:
            self.m_doc.add_key(track.node, float(edit.index), edit.value)
        elif key.node is not None:
            self.m_doc.set_key(track.node, key.node, value=edit.value)
