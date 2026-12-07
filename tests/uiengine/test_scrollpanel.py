"""A scroll panel in the preview (docs/ui/117/clipping-and-masks.md "Scroll areas") on a synthetic scene: its mask
clips the content, the content stands as stored at rest and its ``ScrollInfo.Position`` reads 0, and in Play mode the
wheel and a scroll bar move the content, no further than it overflows."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import (
    BUTTON,
    GEN,
    IMAGE,
    button_file,
    image_file,
    image_node,
    root_node,
    template_container,
)
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import (
    bindings,
    layout,
    operators,
    placeholders,
    playinput,
    playstate,
    scrollpanel,
    uifiles,
    viewmodels,
)
from annotoolbox.uiengine.components import interactions

PANEL_TYPE = "175b823f-ed10-47e9-8be3-8e311e0be8f1"
BAR_TYPE = "ad55d6e7-3783-4574-87fd-bcc313e2f606"
PANEL, ROWS, BAR = (str(uuid.uuid5(uuid.NAMESPACE_URL, f"scroll-{n}")) for n in ("panel", "rows", "bar"))
SCENE = "scrollscene"


def _typed(guid: str, kind: str) -> dict:
    root = root_node(guid)
    phoenixedit.set_raw(root, "WidgetType", phoenix.ref_bytes("ab6b1e33", kind))
    return root


def _file(root: dict, *children: dict) -> bytes:
    builder = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    for node in children:
        builder.add_instance(node)
    builder.finish("scroll")
    return _write("WI", root)


def rows_file() -> bytes:
    """Content 320 high: ten pictures of 32, one under the other."""
    return _file(root_node(ROWS), *(image_node(f"Row{i}", (0.0, 32.0 * i, 0.0)) for i in range(10)))


def panel_file() -> bytes:
    """A scroll panel 100 high: the content, its mask (after it, as in the game's files) and a scroll bar."""
    content = template_container("ui_content", ROWS)
    phoenixedit.set_field(content, "c90bf7fc", True)
    mask = image_node("ui_mask")
    phoenixedit.set_field(mask, "MaskMode", 1)
    phoenixedit.set_field(mask, "Scale", (4.0, 100.0 / 32.0, 1.0))
    return _file(_typed(PANEL, PANEL_TYPE), content, mask, template_container("ScrollBar", BAR, (200.0, 0.0, 0.0)))


def bar_file() -> bytes:
    track = image_node("Track")
    phoenixedit.set_field(track, "Scale", (0.5, 100.0 / 32.0, 1.0))
    return _file(_typed(BAR, BAR_TYPE), track, template_container("Handle", BUTTON))


def scene_file() -> bytes:
    root = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(root, "ReferenceSize", (1920.0, 1080.0))
    builder = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    panel, probe = template_container("Panel", PANEL, (100.0, 100.0, 0.0)), image_node("Probe")
    builder.add_instance(panel)
    builder.add_instance(probe)  # its angle follows the panel's ScrollInfo.ContentSize.y: a binding that reads it
    builder.bind(builder.end(panel, [scrollpanel.SCROLL_INFO[0], scrollpanel.CONTENT_SIZE], field=3),
                 builder.end(probe, [playinput.ROTATION]))  # fmt: skip
    builder.finish("scroll-scene")
    return _write("SC", root)


class Played:
    def __init__(self, tmp_path, rows: bytes | None = None) -> None:
        gen = tmp_path / "game" / GEN
        gen.mkdir(parents=True)
        for key, data in ((IMAGE, image_file()), (SCENE, scene_file()), (PANEL, panel_file()),
                          (ROWS, rows or rows_file()), (BAR, bar_file()), (BUTTON, button_file())):  # fmt: skip
            (gen / key).write_bytes(data)
        self.files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
        self.ctx = layout.CContext(self.files, viewmodels.CSamples())
        self.state = playstate.CPlayState()
        self.place()

    def place(self) -> None:
        self.ctx.m_play = self.state.trees(SCENE)
        self.frame = layout.place(SCENE, self.files.root(SCENE), self.ctx)

    def keep(self, out) -> None:
        for trail, path, value in out.kept:
            self.state.keep(SCENE, trail, path, value)
        self.place()

    def hit(self, *names: str):
        return next(h for h in reversed(self.frame.hits) if h.element.name == names[-1])

    def rows_at(self) -> float:
        """Where the first row stands (reference space)."""
        return layout.apply(self.hit("ui_content").matrix, 0.0, 0.0)[1]


@pytest.fixture
def played(tmp_path) -> Played:
    return Played(tmp_path)


def test_at_rest_the_content_stands_as_stored_under_the_mask(played):
    assert played.rows_at() == 100.0
    content = played.hit("ui_content")
    assert content.size[1] == 320.0
    (clip,) = content.clips  # the mask: its picture 64 x 32 scaled to 256 x 100
    assert layout.bounds(clip.matrix, *clip.size) == pytest.approx((100.0, 100.0, 356.0, 200.0))


def test_the_wheel_scrolls_a_panel_no_further_than_its_content_overflows(played):
    panel = played.hit("Panel")
    assert "scrollpanel" in playinput.kinds(played.ctx, panel)
    assert playinput.scroll_panel(played.ctx, played.frame, panel, -1) is None  # at rest: nothing above
    played.keep(playinput.scroll_panel(played.ctx, played.frame, panel, 1))
    assert played.rows_at() == 100.0 - 40.0
    played.keep(playinput.scroll_panel(played.ctx, played.frame, played.hit("Panel"), 100))
    assert played.rows_at() == pytest.approx(100.0 - 220.0)  # 320 of content in a viewport of 100
    assert playinput.scroll_panel(played.ctx, played.frame, played.hit("Panel"), 1) is None


def test_a_scroll_bar_drag_moves_the_panels_content(played):
    bar = played.hit("ScrollBar")
    top = layout.apply(bar.matrix, 4.0, 0.0)
    drag = playinput.begin_drag(played.ctx, played.frame, playinput.under(played.frame, *top), top)
    assert drag is not None and drag.kind == "scrollbar"
    end = layout.apply(bar.matrix, 4.0, bar.size[1])
    played.keep(playinput.drag_to(played.ctx, played.frame, drag, end, {}))
    assert played.rows_at() == pytest.approx(100.0 - 220.0)


def test_content_that_fits_does_not_scroll(tmp_path):
    played = Played(tmp_path, rows=_file(root_node(ROWS), image_node("Row0")))
    assert playinput.scroll_panel(played.ctx, played.frame, played.hit("Panel"), 1) is None


def _info(played) -> dict:
    return scrollpanel.info(played.frame, played.hit("Panel"), playinput.marks_content(played.ctx))


def test_the_scroll_info_holds_the_contents_extent_the_viewport_and_the_position(played):
    uid = scrollpanel.SCROLL_INFO[0]
    assert _info(played) == {  # vec2s, one part per axis: the rows are 64 wide, the mask 256
        (uid, scrollpanel.SCROLL_POSITION): (0.0, 0.0),
        (uid, scrollpanel.CONTENT_SIZE): (64.0, 320.0),
        (uid, scrollpanel.VISIBLE_SIZE): (256.0, 100.0),
    }
    played.keep(playinput.scroll_panel(played.ctx, played.frame, played.hit("Panel"), 1))
    assert _info(played)[(uid, scrollpanel.SCROLL_POSITION)] == (0.0, 40.0)


def test_content_that_fits_still_reports_its_size(tmp_path):
    played = Played(tmp_path, rows=_file(root_node(ROWS), image_node("Row0")))
    assert played.state is not None and scrollpanel.read(played.frame, played.hit("Panel")) is None
    info = _info(played)
    assert info[(scrollpanel.SCROLL_INFO[0], scrollpanel.CONTENT_SIZE)] == (64.0, 32.0)
    assert info[(scrollpanel.SCROLL_INFO[0], scrollpanel.VISIBLE_SIZE)] == (256.0, 100.0)


def test_the_margin_lengthens_the_content_that_can_be_scrolled(played):
    played.state.keep(SCENE, played.hit("Panel").trail, (scrollpanel.MARGIN,), (0.0, 30.0))
    played.place()
    assert _info(played)[(scrollpanel.SCROLL_INFO[0], scrollpanel.CONTENT_SIZE)] == (64.0, 350.0)
    played.keep(playinput.scroll_panel(played.ctx, played.frame, played.hit("Panel"), 100))
    assert played.rows_at() == pytest.approx(100.0 - 250.0)  # 350 of content (with its margin) in a viewport of 100


def test_a_binding_that_reads_the_content_size_gets_it_once_the_panel_has_been_measured(played):
    def is_turned() -> bool:  # the probe's angle is the content height in degrees: 320 turns its picture
        return any(abs(item.matrix[1]) > 1e-6 for item in played.frame.items)

    assert not is_turned()
    session = interactions.SSession()
    found = interactions.scroll_infos(played.ctx, played.frame, session)
    assert len(found) == 3
    played.keep(SimpleNamespace(kept=found))
    assert is_turned()
    assert interactions.scroll_infos(played.ctx, played.frame, session) == []  # nothing changed: nothing new


def test_a_scroll_position_a_binding_reads_is_the_rest_position():
    """The game's panels show a gradient where ``Position`` is past 0: at rest it is 0, not a made-up flag."""
    end = bindings.SEnd(0, "path", {}, steps=[(bindings.SELF, None)], ids=[0x398E6315, 0x216D33A6])
    greater = next(guid for guid, op in operators.OPERATORS.items() if op.name == "Greater")
    binding = bindings.SBinding({}, greater, [end], [])
    assert placeholders.guess(binding, 0, lambda _end: ("value", "Position")) == 0.0
