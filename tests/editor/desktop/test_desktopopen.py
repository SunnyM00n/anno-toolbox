"""The questions asked before an island opens (desktopopen): what the person chose, None when they cancelled or there
is nothing to choose from."""

from types import SimpleNamespace

from PySide6.QtWidgets import QInputDialog, QMessageBox

from annotoolbox.editor.desktop import desktopopen


def _window(islands: list[str]):
    app = SimpleNamespace(project_islands=lambda: islands)
    return SimpleNamespace(m_app=app)


def test_a_chosen_size_is_returned_as_a_number_and_a_cancel_is_none(monkeypatch):
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: ("1024", True))
    assert desktopopen.grid_tiles(None) == 1024
    assert desktopopen.size_tiles(None) == 1024
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: ("", False))
    assert desktopopen.grid_tiles(None) is None and desktopopen.size_tiles(None) is None


def test_a_project_without_islands_says_so_and_asks_nothing(monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: shown.append(a[2]))
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: (_ for _ in ()).throw(AssertionError("asked")))
    assert desktopopen.project_island(_window([])) is None and shown


def test_the_chosen_project_island_is_returned(monkeypatch):
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: ("a.a7m", True))
    assert desktopopen.project_island(_window(["a.a7m", "b.a7m"])) == "a.a7m"
