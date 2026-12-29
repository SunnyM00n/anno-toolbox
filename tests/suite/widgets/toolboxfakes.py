"""A stand-in for the Toolbox window that an app sits in: its notices (the InfoBars) and a Settings window that sets
what a test says, so a test checks the InfoBar and its action without the whole shell."""

from __future__ import annotations

from PySide6.QtWidgets import QMainWindow

from annotoolbox.suite.widgets import notify


class FakeToolbox(QMainWindow):
    """``m_notices`` as the shell has it; ``edit_settings(page)`` records the page and sets ``sets`` (settings key:
    value) on ``settings``, as a person typing the folders would."""

    def __init__(self, settings, sets: dict[str, str] | None = None) -> None:
        super().__init__()
        self.m_settings = settings
        self.m_notices = notify.CNotices(self)
        self.m_sets = dict(sets or {})
        self.opened: list[str] = []

    def edit_settings(self, page: str = "") -> bool:
        self.opened.append(page)
        for name, value in self.m_sets.items():
            setattr(self.m_settings, name, value)
        return True

    def bar(self, key: str) -> notify.SNote | None:
        """The InfoBar of ``key`` that is shown now."""
        return next((note for note in self.m_notices.bars() if note.key == key), None)


def seat(window, toolbox: FakeToolbox):
    """``window`` as a page of ``toolbox`` (the shell holds an app's window as its child); returns the window."""
    window.setParent(toolbox)
    return window
