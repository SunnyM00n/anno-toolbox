"""``uimodel/protocols``: a class with the right members is a document, a play session and a hit area."""

from __future__ import annotations

from annotoolbox.guiold.play2070 import CPlaySession
from annotoolbox.suite.document.undo import CUndoStack, SCommand
from annotoolbox.uicore.drawlist import SFrame
from annotoolbox.uimodel.edit import EEditOp, SEdit
from annotoolbox.uimodel.protocols import IHitArea, IPlaySession, IUiDocument
from annotoolbox.uimodel.records import SNode
from annotoolbox.uimodel.roles import ERole


class FakeDocument:
    """A read-only document of one node: it supports no edit."""

    source = "fake"
    history = CUndoStack()

    def tree(self):
        return SNode("1", ERole.SCENE_ROOT, "Root")

    def properties(self, node):
        return ()

    def states(self, node):
        return ()

    def tracks(self, node):
        return ()

    def slots(self):
        return ()

    def capabilities(self):
        return frozenset()

    def apply(self, edit):
        raise ValueError(f"{edit.op.value} is not supported")


class FakeHitArea:
    matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    size = (10.0, 10.0)
    trail = ()
    owner = 1

    def accepts(self, kind):
        return kind == "click"


class FakeSession:
    def move(self, x, y, now_ms): ...
    def press(self, now_ms, is_right_button=False): ...
    def release(self, now_ms, is_right_button=False): ...
    def wheel(self, x, y, notches, now_ms, is_horizontal=False): ...
    def key(self, name, now_ms, is_shift_held=False): ...
    def leave(self, now_ms): ...

    def advance(self, now_ms):
        return SFrame((1.0, 1.0))

    def cues(self):
        return []

    def notes(self):
        return []


def test_a_class_with_the_members_is_a_document_a_session_and_a_hit_area():
    assert isinstance(FakeDocument(), IUiDocument)
    assert isinstance(FakeHitArea(), IHitArea)
    assert isinstance(FakeSession(), IPlaySession)


def test_an_object_without_the_members_is_none_of_them():
    assert not isinstance(object(), IUiDocument)
    assert not isinstance(FakeSession(), IUiDocument)


def test_a_read_only_document_refuses_every_edit():
    doc = FakeDocument()
    assert doc.capabilities() == frozenset()
    try:
        doc.apply(SEdit(EEditOp.REMOVE, "1"))
    except ValueError as error:
        assert "remove" in str(error)
    else:
        raise AssertionError("an edit was taken by a read-only document")


def test_the_old_interfaces_play_session_has_the_play_methods_of_the_protocol():
    names = ("move", "press", "release", "wheel", "key", "leave")
    assert all(callable(getattr(CPlaySession, name)) for name in names)
    assert SCommand("x", lambda: None, lambda: None).label == "x"
