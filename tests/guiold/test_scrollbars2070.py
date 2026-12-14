import pytest
from tests.guiold.guioldfakes import node_of, played_dialog, tile_background, window

from annotoolbox.guiold import placed, scroll2070, scrollbars2070
from annotoolbox.guiold.files import SLook, STile

ATLAS = "data/graphics/ui/bars.png"


def _tile(w, h, flags=0):
    return STile(ATLAS, 0, 0, w, h, flags)


def _look(name, columns, rows, tiles):
    return SLook(name, columns, rows, tuple(tiles))


# the vertical bar's shape as the game's file has it: 24 wide, a 24 tall end tile at each end, a thumb of 5 + 5 + 5
VERT = {
    "Normal": _look("Normal", 1, 3, [_tile(24, 24), _tile(24, 2, 64), _tile(24, 24)]),
    "Disabled": _look("Disabled", 1, 3, [_tile(24, 24), _tile(24, 2, 64), _tile(24, 24)]),
    "Thumb_Normal": _look("Thumb_Normal", 1, 3, [_tile(24, 5), _tile(24, 5, 64), _tile(24, 5)]),
    "Thumb_Disabled": _look("Thumb_Disabled", 1, 3, [_tile(24, 5), _tile(24, 5, 64), _tile(24, 5)]),
}
HORZ = {
    "Normal": _look("Normal", 3, 1, [_tile(24, 24), _tile(2, 24, 4), _tile(24, 24)]),
    "Thumb_Normal": _look("Thumb_Normal", 3, 1, [_tile(5, 24), _tile(5, 24, 4), _tile(5, 24)]),
}
LOOKS = {"vert": VERT, "horz": HORZ}


SCROLLBOX_TEMPLATE = "<SCROLLBAR_VERT>2</SCROLLBAR_VERT><SLIDER_AUTOSIZE_THUMB>1</SLIDER_AUTOSIZE_THUMB>"  # [F]


def box(tmp_path, props=SCROLLBOX_TEMPLATE, content=(100, 300), size=(100, 100)):
    inner = window("PANEL", "CONTENT", 0, 0, content[0], content[1])
    body = window("SCROLLBOX", "BOX", 10, 20, size[0], size[1], props + inner)
    root = played_dialog(tmp_path, body)[1]
    return root, scroll2070.CScroll(node_of(root, "BOX"))


def test_the_bar_lies_on_the_boxs_right_edge_as_thick_as_the_tracks_tiles(tmp_path):
    _, scroll = box(tmp_path)
    (bar,) = scrollbars2070.bars_of(scroll, LOOKS)
    assert bar.bar == "vert" and bar.track == (10 + 100 - 24, 20, 24, 100)
    assert bar.ends[0] == (86, 20, 24, 24) and bar.ends[1] == (86, 96, 24, 24)


def test_the_thumb_is_the_shown_share_of_the_travel_and_walks_with_the_scroll_position(tmp_path):
    _, scroll = box(tmp_path)
    (bar,) = scrollbars2070.bars_of(scroll, LOOKS)
    assert bar.thumb[1] == 20 + 24 and bar.thumb[3] == pytest.approx(52 * 100 / 300)  # a travel of 52
    scroll.wheel(-1000)  # to the end
    (bar,) = scrollbars2070.bars_of(scroll, LOOKS)
    assert bar.thumb[1] + bar.thumb[3] == pytest.approx(20 + 100 - 24)


def test_a_thumb_is_never_shorter_than_its_tiles_nor_longer_than_the_travel(tmp_path):
    _, long = box(tmp_path, content=(100, 100000))
    assert scrollbars2070.bars_of(long, LOOKS)[0].thumb[3] == 15
    _, always = box(tmp_path, SCROLLBOX_TEMPLATE.replace(">2<", ">1<"), content=(100, 60))
    assert scrollbars2070.bars_of(always, LOOKS)[0].thumb[3] == 52 and always.reach("vert") == 0


def test_a_thumb_not_sized_by_the_box_keeps_its_own_size(tmp_path):
    _, scroll = box(tmp_path, "<SCROLLBAR_VERT>2</SCROLLBAR_VERT><SLIDER_AUTOSIZE_THUMB>0</SLIDER_AUTOSIZE_THUMB>")
    assert scrollbars2070.bars_of(scroll, LOOKS)[0].thumb[3] == 15
    _, sized = box(tmp_path, "<SCROLLBAR_VERT>2</SCROLLBAR_VERT><SLIDER_AUTOSIZE_THUMB>1</SLIDER_AUTOSIZE_THUMB>")
    assert scrollbars2070.bars_of(sized, LOOKS)[0].thumb[3] > 15


def test_a_box_whose_content_fits_or_that_never_shows_a_bar_draws_none(tmp_path):
    _, fits = box(tmp_path, content=(100, 50))
    assert scrollbars2070.bars_of(fits, LOOKS) == []
    _, never = box(tmp_path, "<SCROLLBAR_VERT>0</SCROLLBAR_VERT>")
    assert scrollbars2070.bars_of(never, LOOKS) == []
    _, bare = box(tmp_path)
    assert scrollbars2070.bars_of(bare, {}) == []  # no template found


def test_two_bars_shorten_each_other_by_the_others_thickness(tmp_path):
    _, scroll = box(
        tmp_path, "<SCROLLBAR_VERT>2</SCROLLBAR_VERT><SCROLLBAR_HORZ>2</SCROLLBAR_HORZ>", content=(300, 300)
    )
    vert, horz = scrollbars2070.bars_of(scroll, LOOKS)
    assert vert.track == (86, 20, 24, 76) and horz.track == (10, 96, 76, 24)
    assert horz.ends[1][0] == 10 + 76 - 24


def test_a_disabled_box_draws_the_disabled_states(tmp_path):
    _, scroll = box(tmp_path)
    (bar,) = scrollbars2070.bars_of(scroll, LOOKS, is_enabled=False)
    assert bar.track_look.name == "Disabled" and bar.thumb_look.name == "Thumb_Disabled"


def test_the_items_are_the_track_then_the_thumb(tmp_path):
    _, scroll = box(tmp_path)
    (bar,) = scrollbars2070.bars_of(scroll, LOOKS)
    quads = scrollbars2070.items(bar)
    assert len(quads) == 6 and {item.atlas for item in quads} == {ATLAS}
    assert quads[0].target[:2] == (86, 20) and quads[3].target[1] == bar.thumb[1]


def test_bars_are_due_after_the_boxs_whole_subtree(tmp_path):
    root, scroll = box(tmp_path)
    entries = placed.frame_of(root)
    names = [entry.node.name for entry in entries]
    due = scrollbars2070.due_after(
        entries, lambda node: scrollbars2070.bars_of(scroll, LOOKS) if node is scroll.m_node else []
    )
    assert list(due) == [len(entries)] and names[-1] == "CONTENT"  # after its last child, the end of the frame
    assert due[len(entries)][0][0].node is scroll.m_node


def test_a_template_name_is_the_boxs_own_reference_or_the_shared_one(tmp_path):
    _, plain = box(tmp_path)
    assert scrollbars2070.template_name(plain.m_node, "vert") == "SCROLLBAR_VERT_TEMPLATE"
    assert scrollbars2070.template_name(plain.m_node, "horz") == "SCROLLBAR_HORZ_TEMPLATE"
    _, named = box(tmp_path, "<SCROLLBAR_VERT_TEMPLATE_REF_ID>MAIN_MENU_BAR</SCROLLBAR_VERT_TEMPLATE_REF_ID>")
    assert scrollbars2070.template_name(named.m_node, "vert") == "MAIN_MENU_BAR"


def test_the_bars_looks_come_from_the_templates_background_and_a_missing_template_gives_none(tmp_path):
    template = (
        "<TEMPLATE><PATHID>SCROLLBAR_VERT_TEMPLATE</PATHID>"
        "<BACKGROUND>data/config/gui/backgrounds/bar.bkg</BACKGROUND></TEMPLATE>"
    )
    entries = {
        "data/config/gui/menudefinitions/bar.tpl": template,
        "data/config/gui/backgrounds/bar.bkg": tile_background(1, 3),
    }
    old, _ = played_dialog(tmp_path, window("PANEL", "P"), entries)
    assert list(scrollbars2070.looks_of(old, "SCROLLBAR_VERT_TEMPLATE")) == ["Normal"]
    assert scrollbars2070.looks_of(old, "SCROLLBAR_HORZ_TEMPLATE") == {}


def test_box_layouts_naming_a_bar_scroll_like_scroll_boxes(tmp_path):
    inner = window("PANEL", "CONTENT", 0, 0, 100, 300)
    body = window("BOXLAYOUT", "LIST", 0, 0, 100, 100, "<SCROLLBAR_VERT>2</SCROLLBAR_VERT>" + inner)
    plain = window("BOXLAYOUT", "PLAIN", 0, 0, 100, 100, inner.replace("CONTENT", "OTHER"))
    root = played_dialog(tmp_path, body + plain)[1]
    assert scroll2070.is_scrolling(node_of(root, "LIST")) and not scroll2070.is_scrolling(node_of(root, "PLAIN"))
