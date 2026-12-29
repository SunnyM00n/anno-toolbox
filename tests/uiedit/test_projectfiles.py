"""Keeping a UI document in the project and dropping its edits (projectfiles): the refusal and the cancel paths."""

from types import SimpleNamespace

from PySide6.QtWidgets import QMessageBox

from annotoolbox.uiedit import problems, projectfiles


def _window(entries: dict):
    files = SimpleNamespace(m_entries=entries, m_prefix="p/", m_extra={})
    return SimpleNamespace(game=SimpleNamespace(m_files=files, m_key="anno117"), project=lambda: None, m_docs={})


def test_a_document_the_checks_refuse_is_not_written(monkeypatch):
    monkeypatch.setattr(problems, "refuse_save", lambda window, doc: True)
    doc = SimpleNamespace(m_key="a.json", to_bytes=lambda: (_ for _ in ()).throw(AssertionError("written")))
    assert projectfiles.keep(_window({}), doc) is False


def test_a_document_that_cannot_be_written_says_why_and_stays_unkept(monkeypatch):
    shown = []
    monkeypatch.setattr(problems, "refuse_save", lambda window, doc: False)
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: shown.append(a[2]))

    def broken() -> bytes:
        raise ValueError("bad file")

    doc = SimpleNamespace(m_key="a.json", to_bytes=broken)
    window = _window({})
    assert projectfiles.keep(window, doc) is False
    assert shown and not window.game.m_files.m_extra
