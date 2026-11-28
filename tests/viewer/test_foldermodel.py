"""The browser's folder model: a long folder gets its first rows at once and the rest in chunks, a path to a row far
down makes the rows before it, and a reset or a filter never lets a waiting chunk reach deleted rows."""

from __future__ import annotations

import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from annotoolbox.viewer import foldermodel
from annotoolbox.viewer.browser import CFileBrowser, folder_index
from annotoolbox.viewer.foldermodel import PATH_ROLE, CFolderModel

BIG = "data/base/big/"


@pytest.fixture(scope="module")
def qt():
    return QApplication.instance() or QApplication([])


def pump(until, seconds: float = 5.0) -> bool:
    end = time.monotonic() + seconds
    while not until() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.002)
    return until()


def paths(count: int) -> list[str]:
    names = [f"{BIG}file_{number:05d}.dds" for number in range(count)]
    return sorted([*names, "data/base/small/a.rdm", "data/base/small/b.dds", "top.txt"])


@pytest.fixture
def model(qt, monkeypatch):
    monkeypatch.setattr(foldermodel, "CHUNK_ROWS", 100)
    made = CFolderModel()
    made.set_source(folder_index(paths(450)))
    return made


def folder_item(model: CFolderModel, path: str):
    index = model.row_of(path)
    assert index.isValid()
    return model.itemFromIndex(index)


def test_a_long_folder_shows_a_chunk_and_the_rest_arrives_on_later_turns(model):
    model.fill(model.row_of("data/"))
    model.fill(model.row_of("data/base/"))
    big = model.row_of(BIG)
    model.fill(big)
    item = model.itemFromIndex(big)
    assert 0 < item.rowCount() < 450
    assert pump(lambda: item.rowCount() == 450)
    assert item.child(449).index().data(PATH_ROLE) == f"{BIG}file_00449.dds"


def test_a_row_far_down_is_made_with_the_rows_before_it_and_the_rest_still_follows(model):
    target = f"{BIG}file_00300.dds"
    row = model.row_of(target)
    assert row.isValid() and row.data(PATH_ROLE) == target
    parent = model.itemFromIndex(row.parent())
    assert 301 <= parent.rowCount() < 450
    assert pump(lambda: parent.rowCount() == 450)
    assert model.row_of(target).data(PATH_ROLE) == target  # the same row once everything is made


def test_a_path_the_tree_does_not_hold_has_no_row(model):
    for missing in ("data/base/none.dds", f"{BIG}file_99999.dds", "gone/x.dds", "data/gone/"):
        assert not model.row_of(missing).isValid()


def test_files_come_after_folders_and_a_files_path_is_its_folders_and_its_name(model):
    top = model.invisibleRootItem()
    assert [top.child(row).text() for row in range(top.rowCount())] == ["data/", "top.txt"]
    assert model.row_of("top.txt").data(PATH_ROLE) == "top.txt"
    assert model.row_of("data/base/small/").data(PATH_ROLE) == "data/base/small/"


def test_a_filter_keeps_the_files_with_its_suffixes_only(qt):
    filtered = CFolderModel()
    filtered.set_source(folder_index(paths(10)), (".rdm",))
    assert not filtered.row_of(f"{BIG}file_00001.dds").isValid()
    assert filtered.row_of("data/base/small/a.rdm").isValid()
    assert not filtered.row_of("data/base/small/b.dds").isValid()


def test_a_reset_while_a_chunk_waits_never_touches_the_deleted_rows(model):
    model.row_of(f"{BIG}file_00010.dds")  # a folder with rows still to come
    model.set_source(folder_index(["only.txt"]))
    pump(lambda: False, 0.2)  # the waiting chunk runs against the new model and finds nothing to do
    assert model.invisibleRootItem().rowCount() == 1


def test_the_browser_reveals_a_far_file_and_selects_it(qt, monkeypatch):
    monkeypatch.setattr(foldermodel, "CHUNK_ROWS", 100)
    tree = type("Tree", (), {})()
    tree.m_paths, tree.m_deleted, tree.m_name, tree.m_game = paths(450), [], "t", "anno117"
    tree.exists = lambda path: path in set(tree.m_paths)
    tree.origins = lambda path: []
    browser = CFileBrowser()
    browser.set_tree(tree)
    browser.reveal(f"{BIG}file_00400.dds")
    assert browser.m_view.currentIndex().data(PATH_ROLE) == f"{BIG}file_00400.dds"
    assert browser.m_view.isExpanded(browser.m_model.row_of(BIG))
    browser.m_view.setCurrentIndex(browser.m_model.row_of("top.txt"))  # a file of the top folder carries its path too
    assert browser.m_view.currentIndex().data(PATH_ROLE) == "top.txt"
