"""The standard save-failed box and the export-to-file flow (``suite.widgets.dialogs``)."""

from __future__ import annotations

from pathlib import Path

import pytest

from annotoolbox.infra.i18n import tr

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QFileDialog, QMessageBox

from annotoolbox.suite.widgets import dialogs


def test_a_save_that_failed_says_the_reason_in_one_box(qt, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **_k: said.append(args[1:]))
    dialogs.save_failed(None, "Sound", OSError("disk full"))
    assert said == [("Sound", tr("common.could_not_save", error=OSError("disk full")))]


def _ask(monkeypatch, name: str) -> None:
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_k: (name, ""))


def test_an_export_is_written_whole_where_the_person_chose(qt, monkeypatch, tmp_path: Path):
    _ask(monkeypatch, str(tmp_path / "a.csv"))
    assert dialogs.export_to(None, "Export", "a.csv", "CSV (*.csv)", lambda: b"x,y\n") == str(tmp_path / "a.csv")
    assert (tmp_path / "a.csv").read_bytes() == b"x,y\n" and not list(tmp_path.glob("*.part"))


def test_a_cancelled_export_writes_nothing_and_builds_nothing(qt, monkeypatch, tmp_path: Path):
    _ask(monkeypatch, "")

    def make() -> bytes:
        raise AssertionError("built for nobody")

    assert dialogs.export_to(None, "Export", "a.csv", "CSV (*.csv)", make) is None


def test_an_export_that_cannot_be_written_is_said_not_raised(qt, monkeypatch, tmp_path: Path):
    said, handled = [], []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **_k: said.append(args[2]))
    _ask(monkeypatch, str(tmp_path))  # a folder is no file
    assert dialogs.export_to(None, "Export", "a", "All (*)", lambda: b"x") is None
    assert len(said) == 1 and str(tmp_path) in said[0]
    assert (
        dialogs.export_to(None, "Export", "a", "All (*)", lambda: b"x", lambda path, exc: handled.append(path)) is None
    )
    assert handled == [str(tmp_path)] and len(said) == 1


def test_the_box_of_a_failed_export_carries_the_title_it_was_given(qt, monkeypatch, tmp_path: Path):
    titles = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **_k: titles.append(args[1]))
    _ask(monkeypatch, str(tmp_path))
    dialogs.export_to(None, "Movie", "a", "All (*)", lambda: b"x", error_title="Export")
    dialogs.export_to(None, "Movie", "a", "All (*)", lambda: b"x")
    assert titles == ["Export", "Movie"]
