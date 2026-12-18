"""The old interface's page over a replaced atlas (docs/texture-intake.md, package 5): the quads cut the same pieces
as over the game's picture, with the replacement's texels, and every size stays the game's; a laid-out text's items
drawn in place."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QColor, QImage, QPainter
from tests.guiold.guioldfakes import GUI

from annotoolbox.guiold import backgrounds, files, scene
from annotoolbox.guiold.color2070 import EShader, SPaint
from annotoolbox.guiold.gui2070 import SWidget
from annotoolbox.guiold.placing import SNode
from annotoolbox.guiold.richbox import PICTURE
from annotoolbox.guiold.view import CAtlases, COldGuiPage, CStage, cut
from annotoolbox.infra.i18n import tr
from annotoolbox.sources import gametree
from annotoolbox.uicore.drawlist import SDrawItem, SPictureRef
from annotoolbox.uicore.matrices import translate
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uimodel import sources

DETAIL = QColor(255, 255, 255)


def atlas(scale: int) -> QImage:
    """4 x 2 cells of 4 px, each its own colour; at 2x with one white texel in cell 5."""
    image = QImage(16 * scale, 8 * scale, QImage.Format.Format_ARGB32)
    for y in range(image.height()):
        for x in range(image.width()):
            cell = y // (4 * scale) * 4 + x // (4 * scale)
            image.setPixelColor(x, y, QColor(cell * 30, 255 - cell * 30, 40))
    if scale > 1:
        image.setPixelColor(8 + 1, 8 + 1, DETAIL)
    return image


def stage_of(tmp_path, scale: int) -> CStage:
    folder = tmp_path / f"x{scale}"
    folder.mkdir()
    atlas(scale).save(str(folder / "a.png"))
    tree = gametree.loose_tree(folder)
    if scale > 1:  # as a tree that reads a replaced texture says
        tree.m_original_size_of = lambda _key: (16, 8)
    return CStage(CAtlases(tree))


def drawn(stage: CStage, items: list, size_px: tuple[int, int] = (24, 8)) -> QImage:
    image = QImage(*size_px, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0))
    painter = QPainter(image)
    stage.draw_items(painter, items)
    painter.end()
    return image


def test_a_background_over_a_replaced_atlas_paints_the_same_pixels(qt, tmp_path):
    items = [
        backgrounds.SItem("a.png", (4.0, 4.0, 4.0, 4.0), (0.0, 0.0, 4.0, 4.0)),  # a rectangle: cell 5
        backgrounds.SItem("a.png", (6.0, -1.0, 4.0, 4.0), (8.0, 0.0, 4.0, 4.0)),  # a numbered cell: 6
        backgrounds.SItem("a.png", (4.0, 0.0, 4.0, 4.0), (16.0, 0.0, 4.0, 4.0), SPaint(EShader.ICON, (0.5, 1.0, 1.0))),
    ]
    plain, replaced = stage_of(tmp_path, 1), stage_of(tmp_path, 2)
    first, second = drawn(plain, items), drawn(replaced, items)
    for x in (2, 10, 18):
        assert second.pixelColor(x, 3) == first.pixelColor(x, 3), x
    assert first.pixelColor(2, 3).red() == 150 and first.pixelColor(10, 3).red() == 180


def test_the_replaced_atlas_keeps_its_detail_when_drawn_larger(qt, tmp_path):
    item = backgrounds.SItem("a.png", (4.0, 4.0, 4.0, 4.0), (0.0, 0.0, 8.0, 8.0))
    assert drawn(stage_of(tmp_path, 2), [item]).pixelColor(1, 1) == DETAIL


def test_sizes_and_icon_cells_count_in_the_games_pixels(qt, tmp_path):
    stage = stage_of(tmp_path, 2)
    image = stage.m_atlases.get("a.png")
    assert (image.width(), stage.m_atlases.size_of("a.png")) == (32, (16, 8))
    rect = cut(image, files.STile("a.png", 5, -1, 4, 4), (16, 8))
    assert rect.getRect() == (8.0, 8.0, 8.0, 8.0)
    assert stage.text_layout.m_layout.m_resources.picture_size("a.png") == (16, 8)  # an <img> in a text: the game's


class LockedDict(dict):
    """A font table that refuses a look from outside its lock."""

    def __init__(self, lock) -> None:
        super().__init__()
        self.m_lock = lock

    def __contains__(self, key) -> bool:
        assert self.m_lock.locked(), "read without the lock"
        return super().__contains__(key)

    def __setitem__(self, key, value) -> None:
        assert self.m_lock.locked(), "written without the lock"
        super().__setitem__(key, value)


def test_the_pages_font_table_is_read_and_written_under_its_lock_and_an_unsettled_dialog_says_so(qt, tmp_path):
    """The reading thread looks the faces up while the window's thread loads them: both take the lock."""
    page = COldGuiPage(gametree.loose_tree(tmp_path))
    page.m_files.fonts = {"Default": files.SFont("Default", "Some Family", 12.0, 400, "fonts/none.ttf")}
    page.m_stage.m_faces = LockedDict(page.m_stage.m_faces_lock)
    page._read_font(page.m_files.fonts["Default"])
    root = SNode(SWidget("FRAME", "F", None, []), {}, (0.0, 0.0, 1.0, 1.0), is_settled=False)
    page._load_faces(root)
    assert dict.get(page.m_stage.m_faces, "fonts/none.ttf") == ""
    assert tr("ui.preview_did_not_settle") in page.m_stage.toolTip()


def test_a_font_the_table_gives_no_family_is_noted_as_a_placeholder(qt, tmp_path):
    page = COldGuiPage(gametree.loose_tree(tmp_path))
    root = SNode(SWidget("LABEL", "L", None, []), {}, (0.0, 0.0, 1.0, 1.0))
    root.font = files.SFont("SuperFont", "", 18.0, 400, "")
    page._load_faces(root)
    assert tr("common.font_placeholder", name="SuperFont") in page.m_stage.toolTip()
    root.font = files.SFont("Console", "Courier New", 14.0, 400, "")  # a named family: the system-font note instead
    page._load_faces(root)
    assert tr("common.font_placeholder", name="Console") not in page.m_stage.toolTip()


def test_a_texts_items_are_drawn_where_the_engine_put_them(qt, tmp_path):
    """The page draws a laid-out text's colour boxes, loose pictures and glyph runs at their places."""
    stage = stage_of(tmp_path, 1)
    style = STextStyle(size=8.0, color=(255, 0, 0))
    items = [
        SDrawItem("box", translate(0.0, 0.0), (4.0, 4.0), color=(0, 0, 255)),
        SDrawItem("image", translate(8.0, 0.0), (4.0, 4.0), picture=SPictureRef("a.png", PICTURE)),
        SDrawItem("text", translate(12.0, 0.0), (8.0, 8.0), color=(255, 0, 0), text="HH", style=style),
    ]
    image = QImage(24, 8, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0))
    painter = QPainter(image)
    stage.draw_text_items(painter, items)
    painter.end()
    assert image.pixelColor(1, 1) == QColor(0, 0, 255) and image.pixelColor(9, 1).green() > 0  # the box, the picture
    reds = [image.pixelColor(x, y).red() for x in range(12, 24) for y in range(8)]
    assert max(reds) > 100 and max(image.pixelColor(x, 6).red() for x in range(0, 12)) == 0  # the glyphs, in place


def test_the_page_draws_a_dialog_and_inspects_the_widget_picked(tree):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from annotoolbox.guiold.view import COldGuiPage

    qt = QApplication.instance() or QApplication([])
    page = COldGuiPage(tree)
    page.resize(1200, 700)
    page.m_is_synchronous = True
    page.open(GUI + "menudefinitions/test.dlg")
    ok = next(n for n in page.m_root.walk() if n.name == "OK")
    page.inspect(ok)
    rows = {page.m_inspector.topLevelItem(i).text(0): page.m_inspector.topLevelItem(i).text(1) for i in range(8)}
    assert rows["Name"] == "OK" and rows["Text"] == "Start"
    page.show()
    qt.processEvents()
    assert not page.m_stage.grab().isNull()
    page.close()


def test_a_dialog_is_placed_as_a_draw_list_and_drawn_through_the_shared_backend(tree):
    """The stage places a built dialog as a draw list: the frame holds the widgets' boxes and pictures, and the page
    paints that frame."""
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QApplication

    from annotoolbox.guiold import files
    from annotoolbox.guiold import scene as oldscene

    QApplication.instance() or QApplication([])
    stage = CStage(CAtlases(tree))
    stage.m_files = files.COldGui(tree)
    stage.m_screen = oldscene.SCREENS["16:9"]
    stage.set_root(
        oldscene.build(
            stage.m_files,
            stage.m_files.dialog(GUI + "menudefinitions/test.dlg"),
            "Normal",
            stage.m_screen,
            stage.measure,
        )
    )
    frame = stage.frame()
    ok = next(n for n in stage.m_root.walk() if n.name == "OK")
    assert frame.size == oldscene.SCREENS["16:9"] and frame.boxes[id(ok)].size == (100.0, 20.0)
    assert frame.items and all(item.owner for item in frame.items)
    stage.resize(640, 360)
    image = QImage(640, 360, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0))
    painter = QPainter(image)
    stage.draw_into(painter, is_bare=True)
    painter.end()
    assert {item.kind for item in frame.items} <= {"image", "fill", "text"}  # and it paints without a picture to find
    stage.close()


def test_the_checks_dock_lists_the_findings_and_holds_the_dialog_against_a_screenshot(tree, tmp_path):
    pytest.importorskip("PySide6")
    import numpy as np
    from PySide6.QtGui import QColor, QImage
    from PySide6.QtWidgets import QApplication

    from annotoolbox.infra.i18n import tr
    from annotoolbox.uiedit import sourcechecks

    QApplication.instance() or QApplication([])
    page = COldGuiPage(tree)
    page.m_is_synchronous = True
    dock = sourcechecks.CSourceChecks(page)
    dock.run()
    assert dock.m_list.topLevelItemCount() == 0 and page.compare(np.zeros((360, 640, 3), np.uint8)) is None  # none open
    page.open(GUI + "menudefinitions/test.dlg")
    dock.run()
    assert dock.m_state.text()  # said, whether or not it found anything
    screen = page.m_stage.m_screen
    width = round(360 * screen[0] / screen[1])  # the shape of the dialog's own screen
    shot = QImage(width, 360, QImage.Format.Format_RGB888)
    shot.fill(QColor(10, 20, 30))
    shot.save(str(tmp_path / "shot.png"))
    assert (
        sourcechecks.read_rgb(tmp_path / "shot.png").shape == (360, width, 3)
        and sourcechecks.read_rgb(tmp_path / "no.png") is None
    )
    report = dock.compare_file(tmp_path / "shot.png")
    assert report is not None and report.window == (width, 360)
    odd = QImage(width + 5, 360, QImage.Format.Format_RGB888)  # more than a pixel off the screen's shape: refused
    odd.fill(QColor(10, 20, 30))
    odd.save(str(tmp_path / "odd.png"))
    assert dock.compare_file(tmp_path / "odd.png") is None
    assert dock.m_state.text() == tr("ui.source_checks_not_comparable")
    page.close()


def test_the_file_list_gives_the_name_the_width_and_the_kind_only_what_it_needs(tree):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QHeaderView

    from annotoolbox.guiold.view import COldGuiPage

    QApplication.instance() or QApplication([])
    page = COldGuiPage(tree)
    page.resize(1200, 700)
    page.show()
    head = page.m_list.header()
    assert head.sectionResizeMode(0) == QHeaderView.ResizeMode.Stretch
    assert head.sectionResizeMode(1) == QHeaderView.ResizeMode.ResizeToContents
    assert page.m_list.columnWidth(0) > 2 * page.m_list.columnWidth(1)
    page.close()


def test_a_page_shows_the_state_asked_for_last_whichever_read_ends_first(styled):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from annotoolbox.guiold.view import COldGuiPage

    QApplication.instance() or QApplication([])
    old, _ = styled
    page = COldGuiPage(old.m_tree)
    path = GUI + "menudefinitions/styled.dlg"
    page.m_is_synchronous = True
    page.open(path)
    page.m_state.setCurrentText("Normal+MouseOver")
    entry = page.m_files.m_entries[path]
    late = page._read(entry, "Normal")  # the read of the state before, ending after the newer one
    page._opened(entry, late, (path, "Normal"))
    assert next(n for n in page.m_root.walk() if n.name == "GO").look.name == "Normal+MouseOver"
    page.close()


def test_the_page_draws_a_state_icons_and_rich_text(styled, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from annotoolbox.guiold.view import COldGuiPage

    qt = QApplication.instance() or QApplication([])
    old, _ = styled
    page = COldGuiPage(old.m_tree)
    page.m_is_synchronous = True
    page.open(GUI + "menudefinitions/styled.dlg")
    page.m_state.setCurrentText("Normal+MouseOver")  # opens the file again in that state
    go = next(n for n in page.m_root.walk() if n.name == "GO")
    assert go.look.name == "Normal+MouseOver"
    page.m_screen.setCurrentText("16:9")  # and on a wider screen
    assert page.m_stage.m_screen == scene.SCREENS["16:9"]
    w, h = page.m_stage.measure("a longer text", None, 0.0)
    assert w > 0 and h > 0 and page.m_stage.measure("a longer text", None, w / 3)[1] > h  # wrapped: more lines
    page.resize(1000, 700)
    page.show()
    qt.processEvents()
    assert not page.m_stage.grab().isNull()
    page.close()


def test_the_old_interface_is_a_tab_of_the_ui_app_that_opens_a_dialog(tree, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from tests.uiedit.uieditfakes import page_kinds

    from annotoolbox.suite import apps
    from annotoolbox.suite.settings import CSettings
    from annotoolbox.uiedit import uihost
    from annotoolbox.uiedit.oldpage import COldWindow

    qt = QApplication.instance() or QApplication([])
    settings = CSettings()
    host = uihost.CUiHost(settings, page_kinds({sources.OLD: lambda: COldWindow(settings)}))
    kinds = apps._ui_kinds()
    assert list(host.m_buttons) == [sources.OLD] and uihost.kind_of(kinds, "anno2070") == sources.OLD
    assert (
        uihost.kind_of(kinds, "anno1404") == sources.PHOENIX
    )  # its Phoenix files; its old interface is picked in the tab
    page = host.show_kind(sources.OLD)
    assert [page.m_game_box.itemData(i) for i in range(page.m_game_box.count())] == ["anno2070", "anno1404", "anno1701"]
    page._opened("anno2070", tree)  # what the background open hands over
    qt.processEvents()
    assert host.game() == "anno2070" and settings.apps["ui"]["old"] == "anno2070"
    page.m_page.m_is_synchronous = True
    page.m_page.open(GUI + "menudefinitions/test.dlg")
    assert page.m_page.m_root is not None and page.m_page.m_root.name == "TEST"
    page._opened("anno1404", tree)  # another game replaces the page
    assert host.game() == "anno1404" and page.m_stack.count() == 1
    host.close()


def test_a_text_runs_top_snaps_once_to_a_screen_pixel_and_a_half_pixel_stays_until_then():
    from PySide6.QtGui import QTransform

    from annotoolbox.guiold.view import snapped_top

    assert snapped_top(QTransform(), 667.0) == 667.0  # at 1:1 on a whole pixel: unchanged
    assert snapped_top(QTransform(), 667.4) == 667.0 and snapped_top(QTransform(), 667.5) == 668.0
    moved = QTransform().translate(0.0, 0.3)  # the label's own place carries the fraction
    assert snapped_top(moved, 1.0) == pytest.approx(1.0 - 0.3)  # device 1.3 -> 1, back to 0.7
    assert snapped_top(QTransform().scale(2.0, 2.0), 3.3) == pytest.approx(3.5)  # device 6.6 -> 7
