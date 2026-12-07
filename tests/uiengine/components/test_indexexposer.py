"""What a list's index updater writes into its items' index exposers."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import LIST, image_node, root_node, scene_pictures, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write
from tests.uiengine.components.componentfakes import with_components

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.uiengine import listlayout
from annotoolbox.uiengine.components import indexexposer

ITEM, SCENE = (str(uuid.uuid5(uuid.NAMESPACE_URL, f"indexexposer-{n}")) for n in ("item", "scene"))
EXPOSER_UID, UPDATER_UID = 0x71000030, 0x71000031
POSITION = phoenixedit.BUILTIN["Position"]


def test_the_display_place_is_a_column_and_row_in_a_grid_and_a_number_in_a_list():
    grid = {listlayout.GRID_COLUMNS: 3}
    assert indexexposer.display_index("grid", grid, 4) == (1.0, 1.0)
    assert indexexposer.display_index("grid", {listlayout.GRID_HORIZONTAL: True, listlayout.GRID_ROWS: 2}, 3) == (
        1.0,
        1.0,
    )
    assert indexexposer.display_index("list", {}, 4) == (4.0, 0.0)


def _item() -> bytes:
    """An item file: its picture's x is the index its exposer holds."""
    root = with_components(root_node(ITEM), ("339a34b3", EXPOSER_UID))
    picture = image_node("Picture")
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(picture)
    wf.bind(wf.end(None, [EXPOSER_UID, indexexposer.DATA_SOURCE_INDEX]), wf.end(picture, [POSITION], 2))
    wf.finish("indexexposer-item")
    return _write("WI", root)


def _list(has_updater: bool) -> bytes:
    root = root_node(LIST)
    phoenixedit.set_raw(root, "WidgetType", phoenix.ref_bytes("ab6b1e33", "dbcf9d78-ce36-4fd1-aaa9-acba02520297"))
    if has_updater:
        with_components(root, ("3346b986", UPDATER_UID))
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(template_container("Item", ITEM))
    wf.finish("indexexposer-list")
    return _write("WI", root)


def _scene() -> bytes:
    root = root_node(SCENE)
    rows = template_container("Rows", LIST)
    values = []
    for i in range(3):
        value = phoenixedit.new_object(SCHEMA, "2df5f3e4", versions=VERSIONS)
        phoenixedit.set_field(value, "PropertyIdPath", [0x30000001, listlayout.ELEMENT + i])
        values.append(value)
    phoenixedit.set_objects(rows, "PropertyValues", values)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(rows)
    wf.finish("indexexposer-scene")
    return _write("WI", root)


def _columns(tmp_path, has_updater: bool) -> list:
    files = {ITEM: _item(), LIST: _list(has_updater), SCENE: _scene()}
    return sorted(x for x, _y in scene_pictures(tmp_path, SCENE, files))


def test_each_item_of_a_list_with_the_updater_reads_its_own_index(tmp_path):
    assert _columns(tmp_path, True) == [0.0, 1.0, 2.0]


def test_without_the_updater_every_item_keeps_the_declared_index(tmp_path):
    assert _columns(tmp_path, False) == [0.0, 0.0, 0.0]
