import csv
import json
import os
from pathlib import Path

import pytest
from tests.fakes import FakeFiles
from tests.flashui.flashuifakes import ICON_PATH as ICON
from tests.flashui.flashuifakes import PICTURE
from tests.othergames.othergamesfakes import MOVIE, PNG_PATH, atlas_table, make_game, ui_files

from annotoolbox.flashui import __main__ as flashui_main
from annotoolbox.flashui import uiexport
from annotoolbox.flashui.uidoc import CMovieDoc
from annotoolbox.flashui.uiproject import CProject
from annotoolbox.formats import feuassets, feuread, imagewrite
from annotoolbox.othergames import ui2205

PIXELS = bytes(i % 256 for i in range(4 * 4 * 4))  # a 4 x 4 atlas, every byte different


def export_files(png: bool = True) -> dict[str, bytes]:
    files = ui_files()
    files["data/ui/blobs/icons_0.dds"] = feuassets.rgba_dds(4, 4, PIXELS)
    if png:
        files[PNG_PATH] = imagewrite.png_bytes(4, 2, bytes(range(32)))
    else:
        del files[PNG_PATH]
        files[ui2205.texture_path(PNG_PATH)] = feuassets.rgba_dds(4, 2, bytes(range(32)))
    files["data/ui/extractedfirefiles/uiassets/unused.png"] = imagewrite.png_bytes(1, 1, bytes(4))
    return files


def exporter(files: dict[str, bytes]) -> uiexport.CExporter:
    return uiexport.CExporter(ui2205.CUiFiles(FakeFiles(files)))


def test_png_files_are_written_and_read_back():
    png = imagewrite.png_bytes(2, 1, bytes(range(8)))
    assert uiexport.png_size(png) == (2, 1)
    pil = pytest.importorskip("PIL.Image")
    import io

    assert pil.open(io.BytesIO(png)).convert("RGBA").tobytes() == bytes(range(8))


def test_a_movie_exports_its_picture_and_its_atlas_icon_cut_out(tmp_path: Path):
    ex = exporter(export_files())
    done = ex.export(ex.movie_items(MOVIE, "test_menu/"), tmp_path)
    assert {i.name: i.status for i in done} == {
        "test_menu/uiassets/button_up.png": "ok",
        "test_menu/icons/icon_a.png": "ok",
    }
    assert uiexport.png_size((tmp_path / "test_menu/icons/icon_a.png").read_bytes()) == (2, 2)
    # the icon is the 2 x 2 block at pixel 1, 1 of the atlas
    assert feuassets.cut(feuassets.CAtlas(atlas_table()).m_entries[0], 4, PIXELS) == PIXELS[20:28] + PIXELS[36:44]
    rows = list(csv.DictReader((tmp_path / "index.csv").open(encoding="utf-8")))
    assert rows[0]["movies"] == "test_menu.feu" and rows[0]["width"] == "4"
    assert json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))[1]["kind"] == "icon"


def test_a_picture_without_a_png_comes_from_its_texture_and_a_missing_one_is_listed(tmp_path: Path):
    ex = exporter(export_files(png=False))
    done = ex.export([ex.item_by_name(PICTURE), ex.item_by_name("data/ui/nowhere.png")], tmp_path)
    assert [i.status for i in done] == ["ok", "missing"]
    assert uiexport.png_size((tmp_path / done[0].name).read_bytes()) == (4, 2)


def test_an_icon_placed_outside_its_atlas_is_listed_and_no_name_leaves_the_folder(tmp_path: Path):
    files = export_files()
    atlas = feuassets.CAtlas(files["data/ui/blobs/icons.bfd"])
    entry = atlas.m_entries[0]
    atlas.m_entries[0] = feuassets.SAtlasEntry(entry.name, entry.width, entry.height, (*entry.matrix[:4], -60.0, -60.0))
    files["data/ui/blobs/icons.bfd"] = atlas.write()  # at 3, 3 of a 4 x 4 atlas: a 2 x 2 icon does not fit
    ex = exporter(files)
    done = ex.export(ex.atlas_items(), tmp_path / "out")  # it raised out of the export: no index, no word
    assert len(done) == 1 and done[0].status.startswith("failed:") and "outside the 4 x 4 atlas" in done[0].status
    assert (tmp_path / "out" / "index.csv").is_file()
    assert uiexport.safe_name("..\\../c:/x/./y.png") == "c_/x/y.png"
    stray = feuread.SExternalImage(0, 0, 0, "..\\..\\..\\outside.png", 0, 0)
    assert ex.item_for(stray).name == "outside.png"


def test_the_shared_pictures_name_the_movies_that_use_them_and_the_atlas_is_cut_by_its_entries(tmp_path: Path):
    ex = exporter(export_files())
    shared = {i.name: i for i in ex.shared_items()}
    assert shared["shared/uiassets/button_up.png"].movies == [MOVIE]
    assert shared["shared/uiassets/unused.png"].movies == []
    atlas = ex.atlas_items()
    assert [i.name for i in atlas] == ["atlases/icons/icons/icon_a.png"] and atlas[0].movies == [MOVIE]
    assert ex.item_by_name(ICON).kind == "icon"
    assert {i.name for i in ex.all_movie_items()} == {"test_menu/uiassets/button_up.png", "test_menu/icons/icon_a.png"}


def test_the_export_command_runs_in_a_batch(tmp_path: Path, monkeypatch, capsys):
    game = make_game(tmp_path, export_files())
    monkeypatch.setenv("ANNO2205_DIR", str(game))
    out = tmp_path / "pics"
    assert flashui_main.main(["export-images", "--to", str(out), "--movie", "test_menu", "--shared"]) == 0
    assert "pictures written" in capsys.readouterr().out
    assert (out / "test_menu/icons/icon_a.png").is_file() and (out / "shared/uiassets/unused.png").is_file()
    assert (out / "atlases/icons/icons/icon_a.png").is_file() and (out / "index.csv").is_file()
    assert flashui_main.main(["export-images", "--to", str(out)]) == 2


def test_a_tree_row_knows_its_picture():
    doc = CMovieDoc(MOVIE, ui_files()[MOVIE], CProject(), ui2205.CUiFiles(FakeFiles(ui_files())))
    root = doc.tree()
    picture = next(n for n in root.children[1].children if n.kind == "image")
    assert doc.picture_ref(picture).path == PICTURE
    assert doc.picture_ref(root.children[0]) is None and doc.picture_ref(None) is None


def test_the_window_offers_the_export_and_writes_one_picture(tmp_path: Path, monkeypatch):
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication, QFileDialog

    from annotoolbox.flashui import uiexportdialog
    from annotoolbox.flashui.uiwindow import CEditorWindow

    QApplication.instance() or QApplication([])
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "settings"))
    monkeypatch.setattr(CEditorWindow, "is_synchronous", True)  # the folder indexed on the test's thread
    window = CEditorWindow(str(make_game(tmp_path, export_files())), str(tmp_path / "edits.json"))
    window.m_movies.setCurrentRow(0)
    images = window.m_tree.topLevelItem(0).child(1)
    window.m_tree.setCurrentItem(images.child(0))
    target = tmp_path / "one.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    assert uiexportdialog.export_one(window, window.doc.picture_ref(window.m_node)) == target
    assert uiexport.png_size(target.read_bytes()) == (4, 2)
    dialog = uiexportdialog.CExportDialog(window)
    assert dialog.m_boxes["selected"].isChecked()
    assert [i.name for i in dialog.items(uiexport.CExporter(window.m_ui))] == ["selected/button_up.png"]
    window.close()


GAME = os.environ.get("ANNO2205_DIR")


@pytest.mark.skipif(not GAME, reason="needs the installed game: ANNO2205_DIR")
def test_the_installed_game_exports_every_picture(tmp_path: Path):
    from annotoolbox.othergames.installs import GAMES

    ex = uiexport.CExporter(ui2205.CUiFiles(GAMES["anno2205"].tree(Path(GAME))))
    done = ex.export(ex.shared_items() + ex.atlas_items(), tmp_path)
    assert sum(1 for i in done if i.status == "ok") > 1600
    assert not [i for i in done if i.status.startswith("failed")]
