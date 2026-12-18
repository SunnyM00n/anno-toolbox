"""A widget file a scene places that the game lacks: the preview says so, and says what the game does about it (the
whole scene fails, not only the widget that places the file)."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import arrange_files, root_node, template_container

from annotoolbox.formats import phoenixedit
from annotoolbox.infra.i18n import tr
from annotoolbox.uiengine import layout

PARENT = str(uuid.uuid5(uuid.NAMESPACE_URL, "missing-parent"))
GONE = str(uuid.uuid5(uuid.NAMESPACE_URL, "missing-child"))


def test_a_missing_placed_file_is_noted_and_the_note_says_the_game_fails_the_scene(tmp_path):
    root = root_node(PARENT)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(template_container("Held", GONE, (0.0, 0.0, 0.0)))
    wf.finish("missing-parent")
    files = arrange_files(tmp_path, **{PARENT: root})
    frame = layout.place(PARENT, files.root(PARENT), layout.CContext(files))
    note = tr("ui.widget_file_not_game", name="Held", template=GONE)
    assert note in frame.notes
    assert "whole scene" in note
