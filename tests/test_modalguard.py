"""The guard against modal dialogs (tests/modalguard.py): a blocking call fails, and a test's own answer wins."""

from __future__ import annotations

import pytest
from tests import modalguard

QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.mark.parametrize(("class_name", "name"), [(c, n) for c, names in modalguard.BLOCKING.items() for n in names])
def test_every_blocking_call_fails_at_once_and_is_noted(class_name, name, monkeypatch):
    calls = modalguard.arm(monkeypatch)  # a second guard over the autouse one: its own list, not the fixture's
    with pytest.raises(modalguard.CModalBlocked, match=f"{class_name}.{name}"):
        getattr(modalguard.widget_class(class_name), name)("a title")
    assert calls == [f"{class_name}.{name}(a title)"]


def test_a_drag_waits_for_the_mouse_and_is_guarded_too(qt, monkeypatch):
    from PySide6.QtGui import QDrag

    modalguard.arm(monkeypatch)
    with pytest.raises(modalguard.CModalBlocked, match="QDrag.exec"):
        QDrag(QtWidgets.QWidget()).exec()


def test_a_dialog_of_a_subclass_is_guarded_too(qt, monkeypatch):
    class CAsk(QtWidgets.QDialog):
        pass

    modalguard.arm(monkeypatch)
    with pytest.raises(modalguard.CModalBlocked):
        CAsk().exec()


def test_a_test_that_patches_the_call_gets_its_own_answer(monkeypatch):
    monkeypatch.setattr(QtWidgets.QMessageBox, "question", lambda *_a: QtWidgets.QMessageBox.StandardButton.No)
    assert QtWidgets.QMessageBox.question(None, "t", "x") == QtWidgets.QMessageBox.StandardButton.No
