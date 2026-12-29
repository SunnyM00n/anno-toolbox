"""The Mods list's daily use, offscreen, on a synthetic mods folder: the filter box, installing by drop, and the clash
icon with its link to the Problems tab."""

from __future__ import annotations

import shutil
import warnings
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication
from tests.modmgr.modmgrfakes import make_mod, make_mods_folder

from annotoolbox.infra.i18n import tr
from annotoolbox.modmgr import clashes, dropinstall
from annotoolbox.modmgr import window as mw
from annotoolbox.suite.link import livelink
from annotoolbox.suite.settings import CSettings

PROBLEMS_COLUMN = 6


def bin_(path):
    shutil.rmtree(path)
    return "the test bin"


@pytest.fixture
def win(qt, tmp_path):
    livelink.reset()
    mods = make_mods_folder(tmp_path)
    settings = CSettings(anno117="", mods=str(mods), workspace=str(tmp_path / "ws"), mods1800=str(tmp_path / "m1800"))
    window = mw.CModManagerWindow(settings, None, is_synchronous=True, lister=set, trash=bin_)
    window.mods = mods
    window.show()
    yield window
    window.close()


def shown(window) -> list[str]:
    """The ModIDs of the top-level rows the filter leaves visible."""
    tree = window.m_tree
    rows = [tree.topLevelItem(n) for n in range(tree.topLevelItemCount())]
    return [row.text(1) for row in rows if not row.isHidden()]


def mime_of(*paths: Path) -> QMimeData:
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    return mime


def drop(window, *paths: Path) -> None:
    mime = mime_of(*paths)  # the event does not own it: it stays alive here
    event = QDropEvent(
        QPointF(5, 5),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(window, event)


def hover(window, *paths: Path) -> bool:
    """Whether the window accepts a drag of ``paths`` entering it."""
    mime = mime_of(*paths)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)  # Qt's one constructor of the event
        event = QDragEnterEvent(
            QPointF(5, 5).toPoint(),
            Qt.DropAction.CopyAction,
            mime,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
    QApplication.sendEvent(window, event)
    return event.isAccepted()


def settle(qt):
    for _ in range(3):
        qt.processEvents()


# the filter


def test_the_filter_keeps_the_rows_that_contain_the_words_and_keeps_nested_mods_with_their_mod(win):
    assert shown(win) == ["alpha", "beta", "gamma"] and not win.m_filter_note.isVisible()
    win.m_filter.setText("ALP")  # case does not matter
    assert shown(win) == ["alpha"]
    win.m_filter.setText("inner")  # a nested match shows below its mod
    beta = next(win.m_tree.topLevelItem(n) for n in range(3) if win.m_tree.topLevelItem(n).text(1) == "beta")
    assert shown(win) == ["beta"] and not beta.child(0).isHidden()
    win.m_filter.setText("beta")  # a matching mod shows its nested mods
    assert shown(win) == ["beta"] and not beta.child(0).isHidden()
    win.m_filter.setText("tools")  # any text column, here the category
    assert shown(win) == ["alpha", "beta", "gamma"]


def test_a_filter_that_matches_nothing_says_so_and_clearing_it_brings_every_mod_back(win):
    win.m_filter.setText("zzz")
    assert shown(win) == [] and win.m_filter_note.isVisible() and "zzz" in win.m_filter_note.text()
    win.m_filter.clear()
    assert shown(win) == ["alpha", "beta", "gamma"] and not win.m_filter_note.isVisible()


def test_the_filter_stays_when_the_list_is_read_again(win):
    win.m_filter.setText("gam")
    win.refresh()
    win.rescan()
    assert shown(win) == ["gamma"]


# the drop


def test_a_dropped_folder_is_installed_like_the_button_does(win, tmp_path):
    source = make_mod(tmp_path / "elsewhere", "delta")
    assert hover(win, source)
    drop(win, source)
    assert (win.mods / "delta" / "modinfo.json").is_file()
    assert "delta" in [win.m_tree.topLevelItem(n).text(1) for n in range(win.m_tree.topLevelItemCount())]
    assert tr("mods.installed_names", names="delta") in win.statusBar().currentMessage()


def test_a_dropped_zip_is_installed(win, tmp_path):
    source = make_mod(tmp_path / "pack", "epsilon")
    archive = tmp_path / "epsilon.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        for file in source.rglob("*"):
            zipped.write(file, Path("epsilon") / file.relative_to(source))
    assert hover(win, archive)
    drop(win, archive)
    assert (win.mods / "epsilon" / "modinfo.json").is_file()


def test_several_dropped_mods_are_each_installed_and_a_stray_file_is_said_to_be_left_out(win, tmp_path):
    first, second = make_mod(tmp_path / "elsewhere", "delta"), make_mod(tmp_path / "elsewhere", "zeta")
    note = tmp_path / "readme.txt"
    note.write_text("not a mod", encoding="utf-8")
    assert hover(win, first, note, second)  # a drop reaches the window only after its drag was accepted
    drop(win, first, note, second)
    assert (win.mods / "delta").is_dir() and (win.mods / "zeta").is_dir()
    assert tr("mods.drop_skipped", n=1) in win.statusBar().currentMessage()


def test_a_drop_that_is_no_folder_or_zip_installs_nothing_and_is_not_accepted(win, tmp_path):
    note = tmp_path / "readme.txt"
    note.write_text("not a mod", encoding="utf-8")
    assert not hover(win, note)
    before = sorted(p.name for p in win.mods.iterdir())
    win.install_dropped([note])  # what the drop would hand over, had a drag with only this been accepted
    assert sorted(p.name for p in win.mods.iterdir()) == before
    assert win.statusBar().currentMessage() == tr("mods.drop_refused")


def test_a_drop_is_taken_only_on_the_mods_page_and_not_while_a_job_runs(win, tmp_path):
    source = make_mod(tmp_path / "elsewhere", "delta")
    win.m_pages.setCurrentIndex(1)  # the Installs page
    assert not hover(win, source)
    win.m_pages.setCurrentIndex(0)
    win.is_checking = True
    assert not hover(win, source)
    win.is_checking = False
    assert hover(win, source) and win.m_drop_hint.isVisibleTo(win)


def test_the_paths_of_a_drag_are_split_into_what_the_install_takes_and_what_it_leaves(tmp_path):
    folder, zipped, other = tmp_path / "f", tmp_path / "a.ZIP", tmp_path / "n.txt"
    folder.mkdir()
    zipped.write_bytes(b"")
    other.write_text("x", encoding="utf-8")
    taken, left = dropinstall.installable([folder, zipped, other, tmp_path / "gone"])
    assert taken == [folder, zipped] and left == [other, tmp_path / "gone"]
    web = QMimeData()
    web.setUrls([QUrl("https://example.org/a.zip"), QUrl.fromLocalFile(str(folder))])
    assert dropinstall.local_paths(web) == [folder]


# the clash icon


def test_a_clash_marks_both_mods_with_an_icon_whose_tooltip_says_what_clashes(win, qt):
    gamma = next(win.m_tree.topLevelItem(n) for n in range(3) if win.m_tree.topLevelItem(n).text(1) == "gamma")
    gamma.setCheckState(0, Qt.CheckState.Checked)  # gamma is incompatible with alpha, which is on
    settle(qt)
    by_id = {win.m_tree.topLevelItem(n).text(1): win.m_tree.topLevelItem(n) for n in range(3)}
    for clashing, other in (("alpha", "gamma"), ("gamma", "alpha")):
        item = by_id[clashing]
        assert not item.icon(PROBLEMS_COLUMN).isNull()
        assert tr("mods.clash.incompatible", other=other) in item.toolTip(PROBLEMS_COLUMN)
    assert by_id["beta"].icon(PROBLEMS_COLUMN).isNull() and not by_id["beta"].toolTip(PROBLEMS_COLUMN)


def test_no_clash_no_icon_and_a_mod_that_is_off_has_none(win):
    items = [win.m_tree.topLevelItem(n) for n in range(win.m_tree.topLevelItemCount())]
    assert all(item.icon(PROBLEMS_COLUMN).isNull() for item in items)  # alpha and beta only: no clash
    assert clashes.clashes_of(None) == {} and clashes.clashes_of(win.m_plan) == {}


def test_a_click_on_the_icon_shows_the_row_in_the_problems_tab_and_other_cells_do_not(win, qt):
    gamma = next(win.m_tree.topLevelItem(n) for n in range(3) if win.m_tree.topLevelItem(n).text(1) == "gamma")
    gamma.setCheckState(0, Qt.CheckState.Checked)
    settle(qt)
    win.m_tabs.setCurrentIndex(0)
    by_id = {win.m_tree.topLevelItem(n).text(1): win.m_tree.topLevelItem(n) for n in range(3)}
    win.m_tree.itemClicked.emit(by_id["gamma"], 1)  # another cell
    assert win.m_tabs.currentIndex() == 0
    win.m_tree.itemClicked.emit(by_id["alpha"], PROBLEMS_COLUMN)  # the row is listed under gamma, which names alpha
    assert win.m_tabs.currentIndex() == 1
    assert win.m_issues.currentItem() is not None and win.m_issues.currentItem().text(2) == "M03"


def test_the_clashes_of_every_kind_of_resolution_finding():
    from types import SimpleNamespace

    plan = SimpleNamespace(
        resolution=SimpleNamespace(
            incompatible=[("a", "b")],
            cycles=[["c", "d", "c"]],
            late_ignored=[("e", "f")],
            deprecated=[("g", "h")],
            duplicates=[("i", "2.0", "i-old")],
        )
    )
    found = clashes.clashes_of(plan)
    assert set(found) == set("abcdeghi")  # f is only named, h is the one left out
    assert found["h"] == [tr("mods.clash.replaced", other="g")] and found["g"] == [tr("mods.clash.replaces", other="h")]
    assert found["c"] == [tr("mods.clash.cycle", cycle="c → d → c")]  # one line though it is in the circle twice
    assert found["i"] == [tr("mods.clash.copies", version="2.0", folder="i-old")]
