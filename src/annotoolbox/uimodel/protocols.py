"""What the UI tools ask of a source: its document, its play session and the hit areas of its frames.

``IUiDocument`` is the editing view of the source's own document (tree, inspector, timeline, values panel, undo),
``IPlaySession`` the shape of ``guiold/play2070.CPlaySession``, ``IHitArea`` a record of ``SFrame.hits``.
docs/ui/source-layers.md, "The package uimodel".
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..suite.document.undo import CUndoStack, SCommand
from ..uicore.drawlist import SFrame
from ..uicore.matrices import Matrix
from .edit import EEditOp, SEdit
from .records import SDataSlot, SNode, SProperty, SState, STrack


@runtime_checkable
class IUiDocument(Protocol):
    """A source's open document as the tools see it; ``source`` is the key of its registered source."""

    source: str
    history: CUndoStack  # the stack every command of ``apply`` is on: undo and redo go through it

    def tree(self) -> SNode:
        """The root element with its children."""
        ...

    def properties(self, node: SNode) -> tuple[SProperty, ...]:
        """The properties of an element, typed."""
        ...

    def states(self, node: SNode) -> tuple[SState, ...]:
        """The states an element has; empty where the source has none."""
        ...

    def tracks(self, node: SNode) -> tuple[STrack, ...]:
        """The tracks that drive an element's properties."""
        ...

    def slots(self) -> tuple[SDataSlot, ...]:
        """The data slots of the document."""
        ...

    def capabilities(self) -> frozenset[EEditOp]:
        """The edits the source supports; an empty set is a read-only document."""
        ...

    def apply(self, edit: SEdit) -> SCommand:
        """Make an edit, already on ``history``, and give its command (for its label); ``ValueError`` where the
        source does not support the edit or it changes nothing."""
        ...


@runtime_checkable
class IHitArea(Protocol):
    """One area of a frame input reaches: where it stands, which element it belongs to and what it takes."""

    matrix: Matrix
    size: tuple[float, float]
    trail: tuple  # the placing instances from the open file down
    owner: int  # id() of the element of the open file it belongs to

    def accepts(self, kind: str) -> bool:
        """Whether the area takes an input of this kind (``click``, ``wheel``, ``drag``...)."""
        ...


@runtime_checkable
class IPlaySession(Protocol):
    """A document played: input in, a frame out. Times are milliseconds from the start."""

    def move(self, x: float, y: float, now_ms: float) -> None: ...

    def press(self, now_ms: float, is_right_button: bool = False) -> None: ...

    def release(self, now_ms: float, is_right_button: bool = False) -> None: ...

    def wheel(self, x: float, y: float, notches: float, now_ms: float, is_horizontal: bool = False) -> None: ...

    def key(self, name: str, now_ms: float, is_shift_held: bool = False) -> None: ...

    def leave(self, now_ms: float) -> None: ...

    def advance(self, now_ms: float) -> SFrame:
        """The frame at ``now_ms``."""
        ...

    def cues(self) -> list[str]:
        """The sounds and events the session raised since the last call."""
        ...

    def notes(self) -> list[str]:
        """What the session could not play."""
        ...
