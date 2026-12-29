"""The core's thumbnail grid (``suite.widgets.thumbgrid``): pictures kept on disk with their records, and a grid that asks
only for the tiles in view, one at a time, and drops what comes late."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QBuffer, QIODevice, QMimeData
from PySide6.QtGui import QColor, QImage

from annotoolbox.infra import keptstore
from annotoolbox.suite.widgets import thumbgrid
from annotoolbox.suite.widgets.thumbgrid import CThumbCache, CThumbGrid, STile


def _png(color: str = "#ff0000", size: tuple[int, int] = (40, 30)) -> bytes:
    image = QImage(*size, QImage.Format.Format_ARGB32)
    image.fill(QColor(color))
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def test_a_kept_picture_comes_back_with_its_record(tmp_path):
    cache = CThumbCache(tmp_path / "thumbs")
    assert cache.get("a") is None  # no folder yet
    cache.put("a", b"picture", {"files": {"x": "1"}, "sample": True})
    assert cache.get("a") == (b"picture", {"files": {"x": "1"}, "sample": True}) and cache.get("b") is None
    cache.put("a", b"again", {"files": {}})  # kept anew: the newer one is read
    assert cache.get("a") == (b"again", {"files": {}})


@pytest.mark.parametrize("damage", [b"", b"not an entry", b"[1, 2]\n", b"{not json\n"])
def test_a_damaged_file_is_no_kept_picture_and_goes(tmp_path, damage):
    cache = CThumbCache(tmp_path)
    cache.put("a", b"picture", {})
    (tmp_path / "a.kept").write_bytes(damage)
    assert cache.get("a") is None
    assert not (tmp_path / "a.kept").exists()
    assert cache.get("missing") is None


def test_a_picture_that_is_empty_or_has_no_record_is_no_kept_picture(tmp_path):
    cache = CThumbCache(tmp_path)
    cache.put("c", b"", {})  # an empty picture: a write that was cut
    assert cache.get("c") is None
    keptstore.write(tmp_path / "d.kept", thumbgrid.THUMB_KIND, thumbgrid.THUMB_KEY, {"png": b"x", "record": [1]})
    assert cache.get("d") is None  # a record that is no object
    keptstore.write(tmp_path / "e.kept", thumbgrid.THUMB_KIND, thumbgrid.THUMB_KEY, [b"x"])
    assert cache.get("e") is None  # not a dict


def _grid(qt, count: int = 60) -> tuple[CThumbGrid, list[str]]:
    """A grid of ``count`` tiles, shown small enough that only its first rows are in view; what it asked for."""
    asked: list[str] = []
    grid = CThumbGrid()
    grid.m_is_waiting = True

    def load(tile: STile) -> tuple[bytes, dict]:
        asked.append(tile.key)
        if tile.key == "t3":
            raise ValueError("no such file")
        return _png(), {thumbgrid.MARK: "sample"} if tile.key == "t1" else {}

    grid.m_load = load
    grid.resize(360, 260)
    grid.show()
    grid.set_tiles([STile(f"t{i}", f"Tile {i}", f"tip {i}", i, has_picture=i != 2) for i in range(count)])
    qt.processEvents()
    grid._m_settle.stop()
    grid._load_next()
    return grid, asked


def test_only_the_tiles_in_view_get_pictures_and_a_text_tile_or_a_failed_one_none(qt):
    grid, asked = _grid(qt)
    seen = grid.in_view()
    assert 0 < len(seen) < 30 and asked == [key for key in seen if key != "t2"]  # in order, one after another
    assert set(grid.m_pictures) == set(seen) - {"t2", "t3"}  # the text tile and the one that failed have none
    assert grid.m_pictures["t1"] != grid.m_pictures["t0"]  # the corner mark of its record
    asked.clear()
    grid._load_next()
    assert asked == []  # nothing in view is missing; the failed one is not asked for again
    grid.verticalScrollBar().setValue(grid.verticalScrollBar().maximum())
    grid._m_settle.stop()
    grid._load_next()
    assert asked and set(asked) == set(grid.in_view()) - set(seen)  # scrolled: the ones that came into view
    grid.close()


def test_new_tiles_keep_the_pictures_of_the_keys_that_stay_and_forgetting_asks_again(qt):
    grid, asked = _grid(qt)
    made = dict(grid.m_pictures)
    asked.clear()
    grid.set_tiles([STile("t0", "Tile 0"), STile("new", "New")])
    grid._m_settle.stop()
    grid._load_next()
    assert asked == ["new"] and grid.m_pictures["t0"] == made["t0"]
    asked.clear()
    grid.forget_pictures()
    grid._m_settle.stop()
    grid._load_next()
    assert asked == ["t0", "new"]
    grid.close()


def test_a_picture_that_comes_after_the_tiles_changed_is_dropped(qt):
    grid, _asked = _grid(qt, count=4)
    grid.m_pictures.clear()
    generation = grid._m_generation
    grid.cancel()
    grid._loaded(generation, "t0", (_png(), {}))  # made for the tiles before
    assert "t0" not in grid.m_pictures
    grid._m_settle.stop()
    grid._loaded(grid._m_generation, "t0", (_png(), {}))
    assert "t0" in grid.m_pictures
    grid.close()


def test_a_chosen_tile_its_menu_and_its_drag_carry_the_apps_payload(qt):
    grid, _asked = _grid(qt, count=4)
    chosen, menus = [], []
    grid.chosen.connect(chosen.append)
    grid.menu_asked.connect(lambda payload, point: menus.append(payload))
    grid.itemActivated.emit(grid.item(1))
    grid._menu(grid.visualItemRect(grid.item(3)).center())
    assert chosen == [1] and menus == [3]
    carried = []

    def mime(tile: STile, image):
        carried.append((tile.key, image is not None))
        return QMimeData()

    grid.m_mime = mime
    grid.mimeData([grid.item(0)])
    grid.mimeData([grid.item(2)])  # a tile of text only: no picture to carry
    assert carried == [("t0", True), ("t2", False)]
    grid.close()


def test_a_picture_being_made_while_the_tiles_change_is_kept_for_a_tile_that_stays(qt):
    grid, asked = _grid(qt, count=4)
    grid.m_pictures.clear()
    generation = grid._m_generation
    grid.set_tiles([STile("t0", "Tile 0"), STile("t1", "Tile 1")])  # a search typed while t0 and t3 are being drawn
    grid._m_settle.stop()
    grid._loaded(generation, "t0", (_png(), {}))
    grid._m_settle.stop()
    assert "t0" in grid.m_pictures and not grid.item(0).icon().isNull()  # still shown: kept, not drawn again
    asked.clear()
    grid._load_next()
    assert "t0" not in asked
    grid._loaded(generation, "t3", (_png(), {}))  # no longer shown: dropped
    assert "t3" not in grid.m_pictures
    generation = grid._m_generation
    grid.forget_pictures()  # what the pictures are made from changed: one made from what was is dropped
    grid._m_settle.stop()
    grid._loaded(generation, "t0", (_png(), {}))
    assert "t0" not in grid.m_pictures
