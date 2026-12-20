"""The own properties of a widget file the running game held (``baseline`` "own"): they start a file's own values, a
binding that read only a value the preview made up leaves them be, and what the placing file gives or a known value
writes wins over them (precedence: given > recorded > made up; docs/apps/ui-editor.md "The baseline")."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, IMAGE, image_file, image_node, root_node, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import baseline, layout, uifiles, viewmodels

POSITION = phoenixedit.BUILTIN["Position"]
VISIBLE = phoenixedit.BUILTIN["Visible"]
FILE, OUTER = (str(uuid.uuid5(uuid.NAMESPACE_URL, n)) for n in ("recorded-own", "recorded-outer"))
FIELD = 0x2891C796


def _uid(name: str) -> str:
    return f"{phoenixedit.unique_id(0x10000000, name):08x}"


def _inner(build) -> bytes:
    root = root_node(FILE)
    picture = image_node("Picture")
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(picture)
    build(wf, picture)
    wf.finish("recorded-own")
    return _write("WI", root)


def _place(tmp_path, files: dict[str, bytes], top: str, own: dict | None) -> list[tuple[float, float]]:
    """Where the pictures stand when the scene places ``top``; ``own``: {property name: [value, share]} the baseline
    holds for FILE (None: no baseline)."""
    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    scene = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(scene, "ReferenceSize", (1920.0, 1080.0))
    placing = phoenixedit.CWidgetFile(SCHEMA, scene, versions=VERSIONS)
    placing.add_instance(template_container("Top", top))
    placing.finish("recorded-scene")
    for key, data in ((IMAGE, image_file()), ("scene", _write("SC", scene)), *files.items()):
        (gen / key).write_bytes(data)
    tree = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    ctx = layout.CContext(tree, viewmodels.CSamples())
    if own is not None:
        data = {"own": {FILE: {_uid(name): value for name, value in own.items()}}}
        ctx.m_baseline = baseline.CBaseline(data, tree)
    frame = layout.place("scene", tree.root("scene"), ctx)
    return [layout.apply(i.matrix, 0, 0) for i in frame.items if i.kind == "image"]


def _made_up_width(wf, picture) -> None:
    """``Width`` (declared 5) written from a field of a game object nobody gave: a value the preview makes up."""
    wf.add_property("Width", "float", 5.0)
    wf.add_property("Obj", "gameobject")
    wf.bind(wf.end(None, [wf.m_unique_ids["Obj"], FIELD]), wf.own("Width"))
    wf.bind(wf.own("Width"), wf.end(picture, [POSITION], 2))


def test_what_the_preview_makes_up_is_the_sample_where_nothing_is_recorded(tmp_path):
    ((across, _),) = _place(tmp_path, {FILE: _inner(_made_up_width)}, FILE, None)
    assert across not in (5.0, 9.0)  # the placeholder of a number written over the declared 5


def test_a_recorded_number_stands_against_a_made_up_one(tmp_path):
    ((across, _),) = _place(tmp_path, {FILE: _inner(_made_up_width)}, FILE, {"Width": [9.0, 95]})
    assert across == 9.0


def test_a_recorded_flag_is_ignored_the_file_holds_none(tmp_path):
    def build(wf, picture):
        wf.add_property("Shown", "bool", True)
        wf.add_property("Obj", "gameobject")
        wf.bind(wf.end(None, [wf.m_unique_ids["Obj"], FIELD]), wf.own("Shown"))
        wf.bind(wf.own("Shown"), wf.end(picture, [VISIBLE]))

    files = {FILE: _inner(build)}
    # a file of an older format may still list one: the preview does not take it (flags measured worse than none)
    assert len(_place(tmp_path / "a", files, FILE, {"Shown": [False, 90]})) == len(
        _place(tmp_path / "b", files, FILE, None)
    )


def test_a_known_value_a_binding_writes_beats_the_recorded_one(tmp_path):
    def build(wf, picture):
        wf.add_property("Width", "float", 5.0)
        wf.bind(wf.constant("float", 7.0), wf.own("Width"))
        wf.bind(wf.own("Width"), wf.end(picture, [POSITION], 2))

    ((across, _),) = _place(tmp_path, {FILE: _inner(build)}, FILE, {"Width": [9.0, 95]})
    assert across == 7.0


def test_a_value_the_placing_file_gives_beats_the_recorded_one(tmp_path):
    def build(wf, picture):
        wf.add_property("Width", "float", 5.0)
        wf.bind(wf.own("Width"), wf.end(picture, [POSITION], 2))

    outer = root_node(OUTER)
    inner = template_container("Inner", FILE)
    wf = phoenixedit.CWidgetFile(SCHEMA, outer, versions=VERSIONS)
    wf.add_instance(inner)
    wf.add_property("Given", "float", 3.0)
    wf.bind(wf.own("Given"), wf.end(inner, [phoenixedit.unique_id(0x10000000, "Width")]))
    wf.finish("recorded-outer")
    files = {FILE: _inner(build), OUTER: _write("WI", outer)}
    ((across, _),) = _place(tmp_path, files, OUTER, {"Width": [9.0, 95]})
    assert across == 3.0


def test_a_recorded_value_of_another_type_is_left_out(tmp_path):
    def build(wf, picture):
        wf.add_property("Width", "float", 5.0)
        wf.bind(wf.own("Width"), wf.end(picture, [POSITION], 2))

    ((across, _),) = _place(tmp_path, {FILE: _inner(build)}, FILE, {"Width": [True, 95]})
    assert across == 5.0  # a flag is no number: the declared 5 stands (``float(True)`` would give 1)


def test_the_baseline_reads_a_files_own_values():
    data = {"own": {"f": {"0000002a": [True, 90], "0000002b": [1234, 70, "e"], "0000002c": [2.5, 85]}}}
    found = baseline.CBaseline(data).own("f")
    assert found[0x2A] == baseline.SOwn(True, 90) and found[0x2B] == baseline.SOwn(1234, 70, True)
    assert found[0x2C].value == 2.5 and baseline.CBaseline(data).own("other") == {}
