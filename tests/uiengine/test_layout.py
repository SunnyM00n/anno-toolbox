"""``uiengine.layout``: a size a file writes is applied as written, 0 included (layout.md "Scale is the size")."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import IMAGE, arrange_files, image_file, image_node, root_node, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import baseline, elements, layout, uifiles, viewmodels

FILE = str(uuid.uuid5(uuid.NAMESPACE_URL, "layout-zero-size"))
SIZE = phoenixedit.BUILTIN["Size"]


def _placed(tmp_path, root: dict) -> layout.SFrame:
    """The widget file ``root`` opened over a loose tree that holds it and the test picture."""
    gen = tmp_path / "game" / phoenix.GENERATED
    gen.mkdir(parents=True)
    (gen / FILE).write_bytes(_write("WI", root))
    (gen / IMAGE).write_bytes(image_file())
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    return layout.place(FILE, files.root(FILE), layout.CContext(files, viewmodels.CSamples()))


def test_a_height_of_zero_a_file_writes_is_drawn_as_zero(tmp_path):
    """The object menu writes the empty buffs list's height, 0, to a transparent picture stored at 1668 x 827: the
    preview kept the stored size, which stretched every box above it."""
    root = root_node(FILE)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    picture = wf.add_instance(image_node("Back"))
    wf.add_property("Height", "float", 0.0)
    wf.bind(wf.own("Height"), wf.end(picture, [SIZE], 3))
    wf.finish("layout-zero-size")
    (item,) = [i for i in _placed(tmp_path, root).items if i.kind == "image"]
    assert item.size[1] * item.matrix[3] == 0.0  # no height drawn


def _recorded_empty(composed, **view):
    """The composed scene placed with a recording of 0 items for its list ``Rows``, under the view switches given."""
    top = elements.tree(composed.root("composed"))
    rows = next(e for e in top.walk() if e.name == "Rows")
    data = {"format": 1, "files": {top.guid: {elements.crc_key(rows)[4:]: {"c": [0, 100]}}}}
    ctx = layout.CContext(composed, viewmodels.CSamples())
    ctx.m_baseline = baseline.CBaseline(data).for_install(composed)
    for name, value in view.items():
        setattr(ctx, name, value)
    return layout.place("composed", composed.root("composed"), ctx), rows


def test_a_list_the_game_never_filled_is_outlined_in_the_design_view_only(composed):
    """Nothing of it is drawn, as the game shows it; the design view gets its list and template rectangles, which a
    click selects through the open file's element."""
    frame, rows = _recorded_empty(composed)
    (ghost,) = frame.ghosts
    assert ghost.owner == id(rows.node) and min(ghost.size) > 0 and min(ghost.list_size) > 0
    assert not [i for i in frame.items if i.owner == id(rows.node)]  # screenshots and the measure see nothing
    assert _recorded_empty(composed, m_is_design_view=False)[0].ghosts == []
    assert _recorded_empty(composed, m_play={})[0].ghosts == []


def test_a_picture_given_its_width_as_size_and_its_height_as_scale_takes_both(tmp_path):
    """The construction menu's arc mask: a stored scale of 0 on one axis, its width written as ``Size`` and its height
    as ``Scale``. The dump holds 70 x 5.6; the preview drew a box of the half-written size, 0 high."""
    root = root_node(FILE)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    node = image_node("Arc")
    phoenixedit.set_field(node, "Scale", (0.5, 0.0, 1.0))
    picture = wf.add_instance(node)
    wf.add_property("Width", "float", 128.0)
    wf.add_property("Factor", "float", 0.25)
    wf.bind(wf.own("Width"), wf.end(picture, [SIZE], 2))
    wf.bind(wf.own("Factor"), wf.end(picture, [phoenixedit.BUILTIN["Scale"]], 3))
    wf.finish("layout-arc")
    (item,) = [i for i in _placed(tmp_path, root).items if i.kind == "image"]
    natural = item.size
    assert (item.matrix[0] * natural[0], item.matrix[3] * natural[1]) == (128.0, 0.25 * natural[1])


def test_a_container_given_one_axis_of_its_size_keeps_its_files_other_axis(tmp_path):
    """The loading screen's blocker: only its height is written, and the dump holds it 1920 wide, the placed file's
    width. The axis nobody wrote was filled with 0 and drawn as a written 0."""
    child_key = str(uuid.uuid5(uuid.NAMESPACE_URL, "layout-sized-child"))
    child = root_node(child_key)
    inner = phoenixedit.CWidgetFile(SCHEMA, child, versions=VERSIONS)
    inner.add_instance(image_node("Fill"))  # 64 x 32
    inner.finish("layout-sized-child")
    root = root_node(FILE)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    held = template_container("Held", child_key)
    wf.add_instance(held)
    wf.add_property("Height", "float", 170.0)
    wf.bind(wf.own("Height"), wf.end(held, [SIZE], 3))
    wf.finish("layout-one-axis")
    files = arrange_files(tmp_path, **{FILE: root, child_key: child})
    frame = layout.place(FILE, files.root(FILE), layout.CContext(files))
    top = elements.tree(files.root(FILE))
    (box,) = [frame.boxes[id(e.node)] for e in top.walk() if e.name == "Held"]
    assert box.size == (64.0, 170.0)
