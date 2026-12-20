"""A written ``Scale`` of 0 in the design view: dropped where it stands for a value the game feeds at run time (an
input's declared 0), kept where a flag of the game's data chose it (the governors bar's connection ring, off in 204
of 204 sessions of its scene; docs/ui/117/layout.md "Scale is the size")."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, IMAGE, image_file, image_node, root_node, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import layout, placeholders, previewdefaults, uifiles, viewmodels

SCALE = phoenixedit.BUILTIN["Scale"]
IF_FALSE_ASSIGN = "e6623aa6"
FILE = str(uuid.uuid5(uuid.NAMESPACE_URL, "zeroscale"))


def _widths(tmp_path, build) -> list[float]:
    """The drawn width of each picture of a file ``build(wf, picture)`` binds, placed in a scene."""
    root = root_node(FILE)
    picture = image_node("Picture")
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(picture)
    build(wf, picture)
    wf.finish("zeroscale")
    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    scene = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(scene, "ReferenceSize", (1920.0, 1080.0))
    placing = phoenixedit.CWidgetFile(SCHEMA, scene, versions=VERSIONS)
    placing.add_instance(template_container("Top", FILE))
    placing.finish("zeroscale-scene")
    for key, data in ((IMAGE, image_file()), ("scene", _write("SC", scene)), (FILE, _write("WI", root))):
        (gen / key).write_bytes(data)
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    frame = layout.place("scene", files.root("scene"), layout.CContext(files, viewmodels.CSamples()))
    return [layout.apply(i.matrix, 1, 0)[0] - layout.apply(i.matrix, 0, 0)[0] for i in frame.items if i.kind == "image"]


def test_a_zero_an_input_declares_is_dropped(tmp_path):
    def build(wf, picture):
        wf.add_property("Width", "float", 0.0)  # the placer gives it at run time
        wf.bind(wf.own("Width"), wf.end(picture, [SCALE], 2))

    assert _widths(tmp_path, build)[0] > 0.0


def test_a_zero_a_flag_chose_stays(tmp_path):
    def build(wf, picture):
        wf.add_property("IsShown", "bool", False)
        wf.bind([wf.constant("float", 0.0), wf.own("IsShown")], wf.end(picture, [SCALE], 2), IF_FALSE_ASSIGN)

    assert _widths(tmp_path, build) == [0.0]  # drawn without width


def test_a_flag_that_is_on_writes_nothing_zero(tmp_path):
    def build(wf, picture):
        wf.add_property("IsShown", "bool", True)
        wf.bind([wf.constant("float", 0.0), wf.own("IsShown")], wf.end(picture, [SCALE], 2), IF_FALSE_ASSIGN)

    assert _widths(tmp_path, build)[0] > 0.0


def test_a_later_plain_write_replaces_the_flags_mark(tmp_path):
    def build(wf, picture):
        wf.add_property("IsShown", "bool", False)
        wf.add_property("Width", "float", 0.0)
        wf.bind([wf.constant("float", 0.0), wf.own("IsShown")], wf.end(picture, [SCALE], 2), IF_FALSE_ASSIGN)
        wf.bind(wf.own("Width"), wf.end(picture, [SCALE], 2))  # the last write is the input's own 0

    assert _widths(tmp_path, build)[0] > 0.0


def test_a_flag_read_as_a_condition_takes_the_defaults_whatever_its_target_is():
    """``named`` types a source by its target (a scale); the condition of an If*Assign is a flag all the same."""
    ends = [SimpleNamespace(kind="constant", ids=[]), SimpleNamespace(kind="path", ids=[1])]
    binding = SimpleNamespace(
        operator=IF_FALSE_ASSIGN, sources=ends, targets=[SimpleNamespace(kind="path", ids=[SCALE])]
    )

    def describe(end):
        return ("float", "Scale") if end is binding.targets[0] else ("bool", "ConnectionIsVisible")

    single, shared = previewdefaults.SDefaults(), previewdefaults.SDefaults(session="multi")
    assert placeholders.guess(binding, 1, describe, False, single) is False
    assert placeholders.guess(binding, 1, describe, False, shared) is True


def test_the_connection_flag_is_off_in_a_single_player_session_and_on_in_a_shared_one():
    single, shared = previewdefaults.SDefaults(), previewdefaults.SDefaults(session="multi")
    assert previewdefaults.bool_for("ConnectionIsVisible", single) is False
    assert previewdefaults.bool_for("ConnectionIsVisible", shared) is True
    assert (
        previewdefaults.bool_for("IsVisible", single) is None
        and previewdefaults.bool_for("ConnectionLost", single) is None
    )
