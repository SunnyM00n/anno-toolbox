"""The Gallery's data (``uiengine.gallerydata``): the layer of each entry, the filter, the group header and the tool tip."""

from __future__ import annotations

from tests.uiengine.test_galleryentries import BUTTON, PANEL, TYPE, _files, _library

from annotoolbox.uiengine import gallerydata as data
from annotoolbox.uiengine import galleryentries as entries_of
from annotoolbox.uiengine import layers, library


def _found():
    return entries_of.entries(_files(), _library())


def test_every_entry_carries_its_layer():
    by_what = {(entry.what, entry.which): entry.layer for entry in _found()}
    assert by_what[("instance", "image")] == ""  # a basic kind belongs to no layer
    assert by_what[("file", PANEL)] == layers.GAME
    assert by_what[("Component", "c-1")] == layers.LIBRARY


def test_a_file_whose_guid_the_library_describes_is_the_librarys():
    files_library = library.CLibrary([library.SItem("Widget type", BUTTON, "Button")])
    found = {entry.which: entry.layer for entry in entries_of.file_entries(_files(), files_library)}
    assert found[BUTTON] == layers.LIBRARY and found[PANEL] == layers.GAME
    assert {entry.layer for entry in entries_of.file_entries(_files(), None)} == {layers.GAME}  # no descriptions


def test_a_library_item_with_a_parent_lists_its_chain_in_the_note():
    items = [library.SItem("Component", "p-1", "Base"), library.SItem("Component", "c-9", "Child", parent="p-1")]
    notes = {entry.which: entry.note for entry in entries_of.library_entries(library.CLibrary(items))}
    assert "Base (" in notes["c-9"] and "Base" not in notes["p-1"]


def test_the_layer_filter_keeps_one_layer_or_all():
    found = _found()
    assert data.by_layer(found, data.ALL_LAYERS) == found
    assert {entry.layer for entry in data.by_layer(found, layers.LIBRARY)} == {layers.LIBRARY}
    assert data.by_layer(found, layers.OURS) == []


def test_visible_applies_group_layer_and_search_together():
    found = _found()
    files = data.visible(found, [], entries_of.FILES, data.ALL_LAYERS, "")
    assert {entry.which for entry in files} >= {BUTTON, PANEL}
    assert data.visible(found, [], entries_of.FILES, layers.LIBRARY, "") == []  # files are the game's
    assert [e.which for e in data.visible(found, [], "Component", layers.LIBRARY, "mouse")] == ["c-1"]
    assert data.visible(found, [], "Component", layers.GAME, "") == []
    assert data.visible(found, [], "no such group", data.ALL_LAYERS, "") == []


def test_a_library_group_names_its_layer_in_the_header():
    groups = {group.key: group for group in entries_of.groups(_found(), [])}
    assert data.group_title(groups["Component"]).endswith(data.layer_label(layers.LIBRARY))
    assert data.layer_label(layers.LIBRARY) not in data.group_title(groups[entries_of.FILES])


def test_the_tip_and_the_tile_title_name_the_layer():
    found = {(entry.what, entry.which): entry for entry in _found()}
    component = found[("Component", "c-1")]
    assert data.layer_label(layers.LIBRARY) in data.tip_of(component).splitlines()[0]
    assert data.tile_title(component) == "[L1] MouseHandler"
    panel = found[("file", PANEL)]
    assert data.tile_title(panel) == panel.title and PANEL in data.tip_of(panel)
    assert data.layer_label("") == "" and TYPE in found[("Widget type", TYPE)].which
