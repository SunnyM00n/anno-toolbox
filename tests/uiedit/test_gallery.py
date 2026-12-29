"""The UI editor's Gallery (``uiedit.gallery`` with ``gallerythumbs``), offscreen on synthetic files: thumbnails drawn
by the preview's engine and kept by what they were drawn from, the groups and the search in the panel, and a tile
added without a question at the pointer, in the units of the file or group it lands in."""

from __future__ import annotations

import uuid

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPointF
from PySide6.QtGui import QGuiApplication, QImage
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import (
    BAR,
    BUTTON,
    GEN,
    IMAGE,
    INNER,
    bar_file,
    button_file,
    checkbox_file,
    image_file,
    image_node,
    inner_file,
    scene_instance,
    template_container,
    ui_file_bytes,
)
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.sources import gametree
from annotoolbox.suite.widgets.thumbgrid import MARK
from annotoolbox.uicore.drawlist import SDrawItem
from annotoolbox.uicore.framepick import SSelection
from annotoolbox.uiedit import designselect, gallery, gallerythumbs
from annotoolbox.uiengine import elements, gallerydata, layout
from annotoolbox.uiengine import galleryentries as entries_of
from annotoolbox.uiengine.layout import SFrame

SCENE, GAME = "galscene", "anno117"
GROUP = uuid.uuid5(uuid.NAMESPACE_URL, "gallery-group")


def scene_file() -> bytes:
    """A panel that places the inner file, twice as large, at (100, 100); the tab bar; a group at (600, 50) whose
    one picture stands 10 to the right of the group's own corner."""
    root = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(root, "ReferenceSize", (1920.0, 1080.0))
    panel = template_container("Panel", INNER, (100.0, 100.0, 0.0))
    phoenixedit.set_field(panel, "Scale", (2.0, 2.0, 1.0))
    template = phoenixedit.new_object(SCHEMA, "2f208351", guid=GROUP.bytes_le, versions=VERSIONS)
    phoenixedit.set_objects(template, "WidgetInstances", [image_node("InGroup", (10.0, 0.0, 0.0))])
    phoenixedit.set_objects(root, "Groups", [template])
    group = scene_instance("fa702d0c", "Box", (600.0, 50.0, 0.0))
    phoenixedit.set_raw(group, "GroupTemplate", phoenix.ref_bytes("2f208351", str(GROUP)))
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    for node in (panel, template_container("Tabs", BAR, (100.0, 700.0, 0.0)), group):
        wf.add_instance(node)
    wf.finish("gallery-scene")
    return ui_file_bytes("SC", root)


@pytest.fixture
def game(tmp_path):
    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    for key, data in ((INNER, inner_file()), (BUTTON, button_file()), (BAR, bar_file()), (IMAGE, image_file()),
                      (SCENE, scene_file())):  # fmt: skip
        (gen / key).write_bytes(data)
    return gametree.loose_tree(tmp_path / "game")


def test_a_thumbnail_is_drawn_once_and_kept_by_the_files_it_was_drawn_from(qt, game, tmp_path):
    index = tmp_path / "index"
    maker = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView())
    data, record = maker.load(BAR)
    image = QImage.fromData(data)
    assert not image.isNull() and image.width() <= 144 and image.height() <= 96
    assert set(record[gallerythumbs.FILES]) == {BAR, BUTTON}  # the file and the files it places
    assert (maker.m_made, maker.m_kept) == (1, 0)
    assert maker.load(BAR)[0] == data and (maker.m_made, maker.m_kept) == (1, 1)
    again = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView())  # the next start of the program
    assert again.load(BAR)[0] == data and (again.m_made, again.m_kept) == (0, 1)
    changed = gallerythumbs.CThumbMaker(game, index, {f"{GEN}{BUTTON}": checkbox_file()}, gallerythumbs.SThumbView())
    changed.load(BAR)
    assert (changed.m_made, changed.m_kept) == (1, 0)  # a file it places has other content: drawn again
    assert changed.load(INNER) and again.load(INNER) and (again.m_made, again.m_kept) == (0, 2)  # INNER is untouched
    other = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView("german"))
    other.load(BAR)
    assert other.m_made == 1  # another language of the texts: a picture of its own
    assert gallerythumbs.cache_name(BAR, gallerythumbs.SThumbView()) != gallerythumbs.cache_name(BAR, other.m_view)
    with pytest.raises(ValueError):
        maker.make("no-such-file")


def test_the_digests_of_the_games_own_files_are_kept_between_sessions_and_a_laid_over_file_is_read_again(
    qt, game, tmp_path, monkeypatch
):
    monkeypatch.setattr(gallerythumbs, "SAVE_DIGESTS_EVERY", 1)
    index = tmp_path / "index"
    first = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView())
    first.load(BAR)
    read, real = [], first.m_files.read
    again = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView())  # the next start of the program
    monkeypatch.setattr(again.m_files, "read", lambda key: (read.append(key), real(key))[1])
    assert again.load(BAR)[0] and again.m_kept == 1
    assert read == []  # no file was read to know the picture is still fresh
    assert again.digest(BAR) == first.digest(BAR) != ""
    over = gallerythumbs.CThumbMaker(game, index, {f"{GEN}{BUTTON}": checkbox_file()}, gallerythumbs.SThumbView())
    assert over.digest(BUTTON) != first.digest(BUTTON)  # the project's file, not the game's kept digest
    assert over.digest(BAR) == first.digest(BAR)


def test_a_damaged_digest_table_is_read_again_from_the_files(qt, game, tmp_path, monkeypatch):
    monkeypatch.setattr(gallerythumbs, "SAVE_DIGESTS_EVERY", 1)
    index = tmp_path / "index"
    first = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView())
    first.load(BAR)
    entry, _key = first._m_digest_entry
    entry.write_bytes(entry.read_bytes()[:-3])
    again = gallerythumbs.CThumbMaker(game, index, {}, gallerythumbs.SThumbView())
    assert not entry.exists() and again._m_kept_digests == {}  # a damaged table is a miss and goes
    assert again.digest(BAR) == first.digest(BAR) != ""  # the file is read and digested again


def test_a_thumbnail_without_a_cache_folder_is_drawn_each_time(qt, game):
    maker = gallerythumbs.CThumbMaker(game, None, {}, gallerythumbs.SThumbView())
    maker.load(INNER)
    maker.load(INNER)
    assert (maker.m_made, maker.m_kept) == (2, 0)
    assert MARK not in maker._shown({gallerythumbs.SAMPLE: False}) and maker._shown({gallerythumbs.SAMPLE: True})[MARK]


def test_a_thumbnail_shows_what_the_file_draws_else_the_files_own_size():
    unit = (1.0, 0.0, 0.0, 1.0, 40.0, 30.0)
    drawn = SFrame((1920.0, 1080.0), [SDrawItem("image", unit, (64.0, 32.0)), SDrawItem("image", unit, (0.0, 0.0))])
    assert gallerythumbs.content_bounds(drawn) == (40.0, 30.0, 104.0, 62.0)
    assert gallerythumbs.content_bounds(SFrame((300.0, 200.0))) == (0.0, 0.0, 300.0, 200.0)  # nothing drawn
    far = SFrame(
        (300.0, 200.0), [SDrawItem("image", unit, (64.0, 32.0)), SDrawItem("image", (1, 0, 0, 1, 9e4, 0), (8.0, 8.0))]
    )
    assert gallerythumbs.content_bounds(far) == (0.0, 0.0, 300.0, 200.0)  # one item far away: not a picture of dust
    masked = SFrame((300.0, 200.0), [SDrawItem("image", unit, (64.0, 32.0), is_mask=True)])
    assert gallerythumbs.content_bounds(masked) == (0.0, 0.0, 300.0, 200.0)


@pytest.fixture
def window(qt, game, tmp_path):
    """The UI editor on the scene, laid out on this thread, the users of every file read, the Gallery in front."""
    from annotoolbox.suite.settings import CSettings
    from annotoolbox.uiedit.uiwindow import CUiWindow, _CGame

    opened = CUiWindow(CSettings(workspace=str(tmp_path / "ws"), project=str(tmp_path / "proj")))
    opened.m_is_layout_synchronous = True
    opened.gallery.m_grid.m_is_waiting = True
    opened.resize(1400, 900)
    opened._opened(GAME, "", _CGame(GAME, game, None))
    opened.m_background.join()
    qt.processEvents()  # the index of who places which file
    opened.open_file(SCENE)
    view = opened.preview
    view.m_is_fit, view.m_zoom, view.m_offset = False, 0.5, QPointF(0, 0)
    opened.show()
    opened.show_dock("Gallery")
    qt.processEvents()
    yield opened
    for doc in opened.m_docs.values():
        doc.m_undo.mark_clean()
    opened.close()
    qt.processEvents()


def _new(window, doc=None) -> elements.SElement:
    """The element the last add made: the selection."""
    assert window.m_selected is not None
    return window.m_selected


def _path(window, *names: str):
    from annotoolbox.uiengine import designpick

    files = window.game.m_files
    for area in window.preview.m_pick.m_areas.order:
        steps = [SSelection(area.path[:depth], area.path[: depth + 1]) for depth in range(len(area.path))]
        found = tuple(designpick.resolve(files, window.doc.m_key, window.m_top, step)[2].name for step in steps)
        if found == names:
            return area.path
    raise KeyError(names)


def test_the_gallery_lists_the_games_files_by_group_and_search_and_draws_the_tiles_in_view(window):
    panel = window.gallery
    keys = [panel.m_group.itemData(row) for row in range(panel.m_group.count())]
    assert keys[:2] == [entries_of.FILES, entries_of.BY_USE] and entries_of.BASIC in keys
    assert entries_of.PROJECT not in keys and entries_of.RECENT not in keys  # nothing of the project, nothing used yet
    assert "(3)" in panel.m_group.itemText(0)  # the three widget files
    assert {entry.which for entry in panel.shown()} == {INNER, BUTTON, BAR}
    button = next(entry for entry in panel.shown() if entry.which == BUTTON)
    assert button.scenes == (SCENE,) and SCENE in gallerydata.tip_of(button) and BUTTON in gallerydata.tip_of(button)
    panel.m_search.setText("taba")
    assert [entry.which for entry in panel.shown()] == [BUTTON]  # the name its instances give it
    panel.m_search.setText(SCENE)
    assert len(panel.shown()) == 3  # the scene that shows them
    panel.m_search.setText("")
    grid = panel.m_grid
    grid._m_settle.stop()
    grid._load_next()
    assert set(grid.m_pictures) == {f"file|{key}" for key in (INNER, BUTTON, BAR)}  # drawn by the preview's engine
    assert window.m_thumbs.m_made == 3
    panel.m_group.setCurrentIndex(keys.index(entries_of.BASIC))
    panel._refill()
    assert [entry.which for entry in panel.shown()] == ["image", "label", "container", "video"]
    assert all(not tile.has_picture for tile in grid.m_tiles.values())  # no picture is made up for a kind
    files = window.game.m_files
    assert panel.m_sources == {"image": INNER, "container": BAR}  # no file here has a label or a video
    assert files.title(INNER) in grid.m_tiles["instance|image"].tip  # the tile names the file its copy comes from
    assert grid.m_tiles["instance|video"].tip == gallerydata.tip_of(panel.shown()[3])  # none ships one: only the rule


def test_a_file_dropped_on_the_scene_is_placed_at_the_pointer_without_a_question(window):
    window.preview.dropped.emit(entries_of.FILE, BUTTON, 300.0, 400.0)
    added = _new(window)
    assert added.kind == "container" and added.template == BUTTON and added.name == "TabA"  # the name its users give
    assert fields.get(added.node, "Position") == (300.0, 400.0, 0.0) and fields.get(added.node, "AnchorPoint") == 0
    assert added.parent is window.m_top and window.doc.dirty
    area = window.preview.m_pick.m_areas.by_path[window.m_selection.path]
    assert layout.apply(area.matrix, 0.0, 0.0) == (300.0, 400.0)  # where it was dropped, as the layout places it
    state = window.settings.apps["ui"]
    assert state["gallery_recent"] == [BUTTON] and "TabA" in window.statusBar().currentMessage()
    keys = [window.gallery.m_group.itemData(row) for row in range(window.gallery.m_group.count())]
    assert entries_of.RECENT in keys  # the group is there at once
    window.undo()
    assert all(element.name != "TabA" for element in window.m_top.walk())  # one step


def test_a_drop_into_an_entered_file_or_a_group_is_in_that_ones_units(window, qt):
    window.preview.dropped.emit(entries_of.FILE, BUTTON, 650.0, 80.0)  # over the group, at the top level
    added = _new(window)
    assert added.parent.name == "Box" and fields.get(added.node, "Position") == (
        50.0,
        30.0,
        0.0,
    )  # from the group's corner
    window.undo()
    panel = _path(window, "Panel")
    window.preview.selected.emit(SSelection(panel, None))  # the panel's file entered
    window.m_background.join()
    qt.processEvents()
    window.preview.dropped.emit(entries_of.INSTANCE, "image", 300.0, 500.0)
    inner = window.m_docs[INNER]
    added = _new(window)
    assert added.kind == "image" and fields.get(added.node, "Position") == (
        100.0,
        200.0,
        0.0,
    )  # the panel is twice as large
    assert inner.dirty and not window.doc.dirty and window.m_selection.level == panel
    assert window.game.m_files.title(INNER) in window.statusBar().currentMessage()  # the file its copy comes from
    assert designselect.edited_doc(window) is inner
    assert window.settings.apps["ui"]["gallery_recent"] == [BUTTON]  # a basic kind is no widget file used last


def test_a_chosen_tile_is_added_at_the_views_centre_and_a_component_needs_a_selection(window):
    window.gallery.add.emit(entries_of.INSTANCE, "container")
    added = _new(window)
    centre = window.preview.to_ref(window.preview.rect().center().toPointF())
    assert fields.get(added.node, "Position") == (centre.x(), centre.y(), 0.0) and added.name == "NewContainer"
    window.preview.selected.emit(SSelection())
    count = len(list(window.m_top.walk()))
    gallery.add_entry(window, "Component", "c7b1e237-0000-0000-0000-000000000000")
    assert len(list(window.m_top.walk())) == count and window.statusBar().currentMessage()  # said, nothing added
    gallery.add_entry(window, "Enum", "whatever")
    assert len(list(window.m_top.walk())) == count


def test_a_dragged_tile_shows_where_it_would_land(window):
    pick, box = window.preview.m_pick, _path(window, "Box")
    area = pick.m_areas.by_path[box]
    x, y = layout.apply(area.matrix, area.size[0] / 2, area.size[1] / 2)
    picture = QImage(40, 30, QImage.Format.Format_ARGB32)
    picture.fill(0xFF00FF00)
    pick.drag_over(QPointF(x * 0.5, y * 0.5), picture)  # the preview shows half size
    assert pick.m_drop is not None and pick.m_drop[2] == box
    shown = window.preview.grab().toImage()
    assert shown.pixelColor(round(x * 0.5), round(y * 0.5)).green() > 120  # the ghost under the pointer
    pick.drag_over(QPointF(5.0, 500.0), picture)
    assert pick.m_drop[2] is None  # no group there: the open file
    pick.drag_over(None)
    assert pick.m_drop is None


def test_a_tiles_menu_opens_the_file_lists_its_scenes_and_copies_its_guid(window, monkeypatch):
    panel = window.gallery
    button = next(entry for entry in panel.m_entries if entry.which == BUTTON)
    actions = dict(panel.menu_actions(button))
    assert len(actions) == 3 and panel.menu_actions(panel.m_entries[0]) == []  # a basic kind has no menu
    by_order = [action for _text, action in panel.menu_actions(button)]
    by_order[2]()
    assert QGuiApplication.clipboard().text() == BUTTON
    asked = []
    monkeypatch.setattr(
        gallery.widgets, "pick_from_list", lambda _w, title, _hint, rows: asked.append(rows("")) or SCENE
    )
    window.open_file(BUTTON)
    by_order[1]()
    assert asked == [[(SCENE, SCENE)]] and window.doc.m_key == SCENE  # the scene chosen from the list is opened
    by_order[0]()
    assert window.doc.m_key == BUTTON
    gallery.show_scenes(window, "no-such")
    assert len(asked) == 1 and window.statusBar().currentMessage()  # no scene: said, no list


def test_f2_renames_the_selected_element_in_the_outline(window):
    window.preview.dropped.emit(entries_of.FILE, BUTTON, 300.0, 400.0)
    item = window.element_tree.currentItem()
    assert item is not None and item.text(0) == "TabA"
    item.setText(0, "OkButton")  # what the editor F2 opens writes
    assert window.m_selected.name == "OkButton"
    assert any(element.name == "OkButton" for element in elements.tree(window.doc.m_root).walk())
    window.undo()
    assert window.m_selected.name == "TabA"
    other = window.m_outline[(_path(window, "Panel")[0][0],)]
    other.setText(0, "Nope")  # not the selected element: put back
    assert other.text(0) == "Panel"
