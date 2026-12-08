"""Our rich-text engine for 2070's markup and sheet (guiold/richmarkup, richstyle, richlayout, richtables), on the
synthetic font (``Body``: a cell of 20, advances 13, the missing glyph 10, a line of 20 with the ascent 16)."""

from __future__ import annotations

import pytest
from tests.guiold.guioldfakes import font_install

from annotoolbox.guiold import measured, richmarkup, richtables
from annotoolbox.guiold.fontfaces import COldMetrics
from annotoolbox.guiold.richbox import BACKGROUND, ICON, PICTURE
from annotoolbox.guiold.richlayout import CRichLayout, SResources
from annotoolbox.guiold.richstyle import root_style
from annotoolbox.uicore import linebreak


def _layout(tmp_path, sheet: str = ""):
    old = font_install(tmp_path, sheet)
    metrics = COldMetrics(old)
    resources = SResources(lambda guid: (32.0, 16.0) if guid == "7" else None,
                           lambda path: (24.0, 12.0) if path == "pic.png" else None,
                           lambda path: (8.0, 6.0) if path.endswith(".bkg") else None)  # fmt: skip
    return CRichLayout(metrics, old.sheet, resources), root_style(metrics, metrics.font("Body"), (255, 255, 255))


def _laid(tmp_path, text: str, width: float | None = 200.0, sheet: str = ""):
    layout, style = _layout(tmp_path, sheet)
    return layout.lay_out(richmarkup.parse(text), style, width)


def _texts(laid) -> list[tuple[float, float, str]]:
    return [(item.matrix[4], item.matrix[5], item.text) for item in laid.items if item.kind == "text"]


def _names(element) -> list[str]:
    return [child if isinstance(child, str) else child.name for child in element.children]


def test_the_markup_is_read_as_tolerantly_as_the_game_reads_it():
    root = richmarkup.parse("a</q>b<b>c</ b>d<i>e<icon guid='7'/>f<br>&amp;<X class='One two'>g")
    assert _names(root) == ["a", "b", "b", "d", "i"]  # a stray end tag dropped, ``</ b>`` closes the b
    held = root.children[-1]  # the i is never closed: it holds the rest
    assert _names(held) == ["e", "icon", "f", "br", "&", "x"]
    assert held.children[-1].classes == ("one", "two") and held.children[1].attrs == {"guid": "7"}
    assert richmarkup.plain_text(root) == "abcdef\n&g"


def _marks(laid) -> list[tuple[str, float, float, tuple[float, float]]]:
    return [(i.picture.name, i.matrix[4], i.matrix[5], i.size) for i in laid.items if i.picture is not None]


def test_a_list_item_draws_its_lists_marker_before_its_first_line_unless_it_names_its_own(tmp_path):
    sheet = (
        "li { display: list-item; } ul { display: block; margin-left: 14px; list-style-image: url('a.bkg'); } "
        ".done { list-style-image: url('b.bkg'); }"
    )
    laid = _laid(tmp_path, '<ul><li>HO</li><li class="done">HO</li></ul>', sheet=sheet)
    assert _marks(laid) == [("a.bkg", 6.0, 7.0, (8.0, 6.0)), ("b.bkg", 6.0, 27.0, (8.0, 6.0))]
    plain = _laid(tmp_path / "plain", "<ul><li>HO</li></ul>", sheet="li { display: list-item; }")
    assert _marks(plain) == []


def test_a_picture_made_a_block_is_drawn_at_its_own_size(tmp_path):
    sheet = ".sender { display: block; margin-top: 5px; margin-bottom: 5px; }"
    laid = _laid(tmp_path, '<icon class="sender" type="autosize" guid="7"/>', sheet=sheet)
    assert _marks(laid) == [("icon:7", 0.0, 5.0, (32.0, 16.0))] and laid.height == 26.0


def test_a_plain_text_breaks_where_the_labels_line_breaker_breaks(tmp_path):
    layout, style = _layout(tmp_path)
    text = "HO HOO OH HHHHHHHH O"
    laid = layout.lay_out(richmarkup.parse(text), style, 60.0)
    sized = layout.m_metrics.sized(style.font, style.cell)
    core = layout.m_metrics.style_of(style.font)
    core.is_wrapping = True
    assert [t for _x, _y, t in _texts(laid)] == linebreak.lay_out(
        text, core, 60.0, 0.0, sized, measured.BREAK_RULES
    ).lines
    assert laid.height == 20.0 * len(_texts(laid))


def test_runs_of_two_sizes_share_one_baseline(tmp_path):
    laid = _laid(tmp_path, "<big>H</big>H", sheet="big { font-size: 40px; }")
    assert _texts(laid) == [(0.0, 0.0, "H"), (26.0, 16.0, "H")]  # ascents 32 and 16: one baseline at 32
    assert laid.height == 40.0 and laid.items[0].style.size == 40.0


def test_a_block_takes_its_margins_padding_width_and_backgrounds(tmp_path):
    sheet = r"""box { display: block; margin-top: 5px; margin-left: 4px; padding-left: 3px; padding-top: 2px;
    background-color: #010203; background-image: url("data\config\x.bkg"); }"""
    laid = _laid(tmp_path, "<box>HO</box>H", 100.0, sheet)
    assert laid.boxes[0].rect == (4.0, 5.0, 96.0, 22.0)  # the width left by the margin, the content's height + padding
    color, picture = laid.items[0], laid.items[1]
    assert (color.kind, color.color, color.size) == ("box", (1, 2, 3), (96.0, 22.0))
    assert (picture.picture.name, picture.picture.origin) == ("data/config/x.bkg", BACKGROUND)
    assert _texts(laid) == [(7.0, 7.0, "HO"), (0.0, 27.0, "H")]  # inside the padding; the next line below the block
    assert laid.height == 47.0


def test_an_inline_block_shrinks_to_what_it_holds_and_stays_whole_on_a_line(tmp_path):
    sheet = "ib { display: inline-block; padding-left: 2px; } .w { display: inline-block; width: 50%; }"
    laid = _laid(tmp_path, "HO <ib>HO HO</ib>", 60.0, sheet)
    box = next(box for box in laid.boxes if box.kind == "inline-block")
    assert box.rect == (0.0, 20.0, 60.0, 40.0)  # too wide for the rest of the line: a line of its own, wrapped inside
    share = next(box for box in _laid(tmp_path, '<i class="w">H</i>', 100.0, sheet).boxes if box.kind == "inline-block")
    assert share.rect[2] == 50.0


def test_an_icon_of_type_autosize_in_capitals_is_as_high_as_the_line(tmp_path):
    laid = _laid(tmp_path, '<ICON TYPE="AUTOSIZE" GUID="7"/>H', None)  # the files write the value in capitals
    (size,) = [item.size for item in laid.items if item.kind == "image"]
    assert size == (40.0, 20.0)


def test_icons_and_pictures_take_the_lines_height_their_class_or_their_own_size(tmp_path):
    laid = _laid(tmp_path, '<icon guid="7" type="autosize"/>H<icon guid="7" class="ti"/><img src="pic.png" width="48"/>'
                 '<img src="[REWARD_PICTURE]"/>', None, ".ti { width: 10px; }")  # fmt: skip
    pictures = [(item.picture.name, item.picture.origin, item.size) for item in laid.items if item.kind == "image"]
    assert pictures == [
        ("icon:7", ICON, (40.0, 20.0)),
        ("icon:7", ICON, (10.0, 5.0)),
        ("pic.png", PICTURE, (48.0, 24.0)),
    ]
    assert laid.width == 40.0 + 13.0 + 10.0 + 48.0 and laid.height == 24.0  # the [TAG] picture is the game's


def test_a_break_ends_a_line_and_one_at_the_end_adds_none(tmp_path):
    assert _laid(tmp_path, "HO<br/>").height == 20.0
    assert [y for _x, y, _t in _texts(_laid(tmp_path, "HO<br><br>H\nO"))] == [0.0, 40.0, 60.0]


def test_alignment_justification_and_dots(tmp_path):
    centred = _laid(tmp_path, "<c>HO</c>", 100.0, "c { display: block; text-align: center; }")
    assert _texts(centred) == [(37.0, 0.0, "HO")]
    justified = _laid(tmp_path, "<j>HO HO HO</j>", 70.0, "j { display: block; text-align: justify; }")
    assert _texts(justified) == [(0.0, 0.0, "HO"), (44.0, 0.0, "HO"), (0.0, 20.0, "HO")]  # the last line as it is
    dotted = _laid(tmp_path, "<d>HOHOHOHO</d>", 60.0, "d { display: block; overflow: dotted; }")
    assert _texts(dotted) == [(0.0, 0.0, "HO...")]  # 26 and three dots of 10 inside 60, on one line
    kept = _laid(tmp_path, "<p>H  O</p>", None, "p { display: block; white-space: pre; }")
    assert _texts(kept) == [(0.0, 0.0, "H  O")]


def test_a_gradient_is_an_effect_of_its_runs_and_a_font_family_picks_a_face_of_the_table(tmp_path):
    laid = _laid(tmp_path, "<g>H</g>", None, "g { color: #ff0000; gradient-color: #0000ff; font-family: Test; }")
    item = laid.items[0]
    assert item.color == (255, 0, 0) and item.effects == {"gradient": {"color": (0, 0, 255)}}
    assert item.style.font == "Body" and item.style.family == "Test Sans"


def test_an_element_with_its_own_color_keeps_the_gradient_its_parent_sets(tmp_path):
    sheet = "h { color: #ffffff; gradient-color: #0000ff; } g { color: #ff0000; }"
    laid = _laid(tmp_path, "<h>A<g>B</g></h>", None, sheet)
    inner = [item for item in laid.items if item.kind == "text" and "B" in item.text][0]
    assert inner.color == (255, 0, 0) and inner.effects == {"gradient": {"color": (0, 0, 255)}}


def test_an_inline_element_that_holds_a_paragraph_is_laid_as_a_block(tmp_path):
    laid = _laid(tmp_path, "H<span>O<p>H</p></span>", 200.0, "p { display: block; }")
    assert [y for _x, y, _t in _texts(laid)] == [0.0, 20.0, 40.0]


def test_a_tables_columns_spacing_spans_and_cells(tmp_path):
    text = ('<table cellspacing="2"><tr><td>HO</td><td width="50">H</td></tr>'
            '<tr><td colspan="2" class="bg">HOHO</td></tr></table>')  # fmt: skip
    sheet = r"""table { display: table; } tr { display: table-row; } td { display: table-cell; }
    .bg { background-image: url("data\config\cell.bkg"); }"""
    laid = _laid(tmp_path, text, None, sheet)
    boxes = [(box.kind, box.rect) for box in laid.boxes if box.kind in ("table", "cell")]
    assert boxes == [("table", (0.0, 0.0, 82.0, 46.0)), ("cell", (2.0, 2.0, 26.0, 20.0)),
                     ("cell", (30.0, 2.0, 50.0, 20.0)), ("cell", (2.0, 24.0, 78.0, 20.0))]  # fmt: skip
    cell_picture = next(item for item in laid.items if item.picture is not None)
    assert (cell_picture.matrix[4:], cell_picture.size) == ((2.0, 24.0), (78.0, 20.0))
    tall = _laid(tmp_path, "<table><tr><td>H</td><td>H<br>H</td></tr></table>", None, sheet)
    assert _texts(tall)[0][1] == 10.0  # a cell is centred in its row


@pytest.mark.parametrize(("target", "fixed", "widths"), [
    (50.0, False, [10.0 + 20.0 * 20.0 / 60.0, 20.0 + 20.0 * 40.0 / 60.0]),  # between: by how much each would grow
    (100.0, False, [30.0, 60.0]), (180.0, True, [60.0, 120.0]),  # all fit; a set width shares the rest by width
    (20.0, False, [10.0, 20.0]),  # too narrow: the narrowest
])  # fmt: skip
def test_column_widths_follow_the_automatic_table_layout(target, fixed, widths):
    assert richtables.column_widths([10.0, 20.0], [30.0, 60.0], target, fixed) == pytest.approx(widths)
