"""A modal dialog in a test waits for a click that never comes: every blocking dialog call fails the test instead
(``tests/conftest.py`` arms it for each test). A test that means a dialog to open patches the call with its answer.
"""

from __future__ import annotations

# class -> the calls of it that block until the user answers
BLOCKING = {
    "QDialog": ("exec",),
    "QMessageBox": ("exec", "question", "warning", "information", "critical", "about", "aboutQt"),
    "QFileDialog": ("exec", "getOpenFileName", "getOpenFileNames", "getSaveFileName", "getExistingDirectory"),
    "QInputDialog": ("exec", "getText", "getMultiLineText", "getItem", "getInt", "getDouble"),
    "QColorDialog": ("exec", "getColor"),
    "QFontDialog": ("exec", "getFont"),
    "QMenu": ("exec",),
    "QDrag": ("exec",),  # a drag runs its own loop until the mouse button is let go
}


class CModalBlocked(AssertionError):
    """A test reached a dialog that would have waited for the user."""


def _blocked(call: str, calls: list[str]):
    def fail(*args, **kwargs):
        said = " ".join(str(a) for a in args if isinstance(a, str))
        calls.append(f"{call}({said})")
        raise CModalBlocked(f"{call} would block the test: patch it with the answer the test means ({said})")

    return fail


def widget_class(class_name: str):
    """The Qt class ``class_name`` of ``BLOCKING`` (``QDrag`` lives in ``QtGui``, the dialogs in ``QtWidgets``)."""
    from PySide6 import QtGui, QtWidgets

    return getattr(QtWidgets, class_name, None) or getattr(QtGui, class_name)


def arm(monkeypatch) -> list[str]:
    """Patch every blocking call; the list returned names the ones a test reached (a slot swallows the raise, so
    the fixture checks the list too). Nothing is patched without PySide6."""
    calls: list[str] = []
    try:
        from PySide6 import QtWidgets  # noqa: F401  # is the extra there
    except ImportError:
        return calls
    for class_name, names in BLOCKING.items():
        widget = widget_class(class_name)
        for name in names:
            monkeypatch.setattr(widget, name, _blocked(f"{class_name}.{name}", calls))
    return calls
