"""Help > Report a crash: the newest of the helper library's reports is found and shown, the new-issue page carries a
fixed text only (nothing of the report, no path, no name), and every edition puts the entry into the Help menu
(offscreen; what the dialog looks like is only seen on a screen)."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMainWindow, QMessageBox

from annotoolbox.suite.shell import centralmenu
from annotoolbox.suite.shell.help import crashreport

REPORT = "Anno 117 helper library crash report, version 1\r\n[exception]\r\ncode: 0xC0000005\r\n[end]\r\n"


@pytest.fixture
def window(qt):
    shown = QMainWindow()
    yield shown
    shown.deleteLater()


def test_the_newest_report_is_found(tmp_path):
    assert crashreport.find_newest(tmp_path) is None
    assert crashreport.read_newest(tmp_path / "missing") is None
    for name in ("crash-2026-11-26-21-37-24.txt", "crash-2026-11-27-08-00-01.txt", "helper-library.log"):
        (tmp_path / name).write_text(REPORT, encoding="utf-8", newline="")
    found = crashreport.read_newest(tmp_path)
    assert found.path.name == "crash-2026-11-27-08-00-01.txt" and not found.error
    assert found.text == REPORT.replace("\r\n", "\n")  # read as text: the line ends as Python's


def test_a_report_too_large_is_not_read(tmp_path, monkeypatch):
    (tmp_path / "crash-2026-11-26-21-37-24.txt").write_text(REPORT, encoding="utf-8")
    monkeypatch.setattr(crashreport, "REPORT_MAX_BYTES", 10)
    found = crashreport.read_newest(tmp_path)
    assert found.text == "" and "larger than" in found.error


def test_the_issue_page_carries_the_fixed_text_only(monkeypatch):
    monkeypatch.setattr(crashreport.updates, "RELEASES", "")
    url = urlparse(crashreport.make_issue_url())
    assert (url.scheme, url.netloc, url.path) == ("https", "github.com", f"/{crashreport.REPOSITORY}/issues/new")
    query = parse_qs(url.query)
    assert query == {"title": [crashreport.ISSUE_TITLE], "labels": ["crash"], "body": [crashreport.ISSUE_BODY]}
    assert urlparse(crashreport.make_issue_url("someone/elsewhere")).path == "/someone/elsewhere/issues/new"


def test_the_dialog_shows_the_report(window, tmp_path, monkeypatch):
    (tmp_path / "crash-2026-11-26-21-37-24.txt").write_text(REPORT, encoding="utf-8", newline="")
    opened = []
    monkeypatch.setattr(crashreport.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    found = crashreport.read_newest(tmp_path)
    dialog = crashreport.show_found(window, tmp_path, found)
    try:
        assert dialog.m_text.toPlainText() == REPORT.replace("\r\n", "\n")
        assert dialog.m_text.isReadOnly()
        dialog.m_issue.click()
        dialog.m_folder.click()
        assert opened[0].startswith("https://github.com/") and opened[1].startswith("file:")
    finally:
        dialog.close()
        dialog.deleteLater()


def test_no_report_and_an_unreadable_one_say_so(window, tmp_path, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: said.append(("info", args[2])))
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: said.append(("warning", args[2])))
    crashreport.show(window, tmp_path, is_waiting=True)
    unread = crashreport.SCrashFile(tmp_path / "crash-x.txt", "", "denied")
    assert crashreport.show_found(window, tmp_path, unread) is None
    assert said[0][0] == "info" and str(tmp_path) in said[0][1]
    assert said[1][0] == "warning" and "denied" in said[1][1]


def test_every_edition_puts_the_entry_into_help(window, monkeypatch):
    shown = []
    monkeypatch.setattr(crashreport, "show", lambda parent, *args: shown.append(parent))
    actions = centralmenu.attach_help_entries(window)
    assert [action.text() for action in actions] == ["Report a crash…"]
    assert actions[0] in centralmenu.menu_of(window, centralmenu.HELP).actions()
    actions[0].trigger()
    assert shown == [window]
