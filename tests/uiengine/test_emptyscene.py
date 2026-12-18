"""A scene with nothing to draw at rest, whose bindings read what the game fills at run time, says so; one that draws
something, or reads nothing of the game, does not."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import arrange_files, image_node, root_node

from annotoolbox.formats import phoenixedit
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import layout

KEY = str(uuid.uuid5(uuid.NAMESPACE_URL, "empty-scene"))
FIELD = 0x2891C796
NOTE = tr("ui.filled_at_run_time")


def _placed(tmp_path, is_reading: bool, has_picture: bool) -> layout.SFrame:
    root = root_node(KEY)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_property("Width", "float", 5.0)
    wf.add_property("Obj", "gameobject")
    if has_picture:
        wf.add_instance(image_node("Picture"))
    if is_reading:
        wf.bind(wf.end(None, [wf.m_unique_ids["Obj"], FIELD]), wf.own("Width"))
    wf.finish("empty-scene")
    files = arrange_files(tmp_path, **{KEY: root})
    return layout.place(KEY, files.root(KEY), layout.CContext(files))


def test_a_scene_with_nothing_at_rest_that_reads_the_games_data_is_said_to_be_filled_at_run_time(tmp_path):
    assert NOTE in _placed(tmp_path, is_reading=True, has_picture=False).notes


def test_a_scene_that_draws_something_says_nothing(tmp_path):
    assert NOTE not in _placed(tmp_path, is_reading=True, has_picture=True).notes


def test_a_scene_that_reads_nothing_of_the_game_says_nothing(tmp_path):
    assert NOTE not in _placed(tmp_path, is_reading=False, has_picture=False).notes
