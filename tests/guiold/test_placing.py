"""2070's placing rules on synthetic dialogs: the screen and the frame anchors, client areas, layout modes, box layouts,
autosize, cards, and the draw record (clip, alpha, scale, rotation, order)."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.guiold.guioldfakes import GUI, pick_at, placed_nodes

from annotoolbox.guiold import files, placed, placing, scene
from annotoolbox.sources import gametree

OFFSETS = (
    "<BackgroundLayout><m_localIconFileMap><i>data/graphics/ui/a.png</i></m_localIconFileMap><BackgroundInfo><i>"
    "<LayoutName>Normal</LayoutName><flags>0</flags><m_XSize>1</m_XSize><m_YSize>1</m_YSize>"
    "<ClientAreaOffsets><left>10</left><top>20</top><right>6</right><bottom>4</bottom></ClientAreaOffsets>"
    "<IconList/></i></BackgroundInfo></BackgroundLayout>"
)
FRAME = "<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>{}</FRAME>"
AUTOSIZE_BOTH = "<AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>2</AUTOSIZEORIENTATION>"


def test_a_resizing_labels_text_wraps_at_its_box_its_maximum_or_nowhere():
    """``RESIZEPARENTWINDOW``: a box that keeps its width wraps there (inside its padding); one that takes its width
    from the text wraps at its ``MAXSIZE``, else not; without ``ENABLE_LINEBREAK`` nothing wraps."""
    label = placing.SNode(scene.SWidget("LABEL", "L", None, []), {"PADDINGLEFT": "3", "MAXSIZE": "50; 0",
                          "TEXTSETTING": {"ENABLE_LINEBREAK": "1"}}, (0.0, 0.0, 40.0, 10.0), local=(0.0, 0.0, 40.0, 10.0))  # fmt: skip
    assert placing.wrap_width(label, (1,)) == 37.0 and placing.wrap_width(label, (0, 1)) == 47.0
    label.props["MAXSIZE"] = "0; 0"
    assert placing.wrap_width(label, (0,)) == 0.0
    label.props["TEXTSETTING"] = {}
    assert placing.wrap_width(label, (1,)) == 0.0
    label.props["ENABLE_LINEBREAK"] = "1"  # a label without the setting block: its own properties
    label.props["TEXTSETTING"] = {"ENABLE_LINEBREAK": ""}
    label.props["RESIZEPARENTWINDOW"] = "2"
    label.text = "text"
    assert placing.wrap_width(label, (1,)) == 37.0 and placing.resize_axes(label) == (1,)


def _widget(kind: str, name: str, extent: tuple, props: str = "", inside: str = "") -> str:
    left, top, width, height = extent
    return (
        f"<{kind}><PATHID>{name}</PATHID><EXTENT><LEFT>{left}</LEFT><TOP>{top}</TOP><WIDTH>{width}</WIDTH>"
        f"<HEIGHT>{height}</HEIGHT></EXTENT>{props}{inside}</{kind}>"
    )


def _build(tmp_path: Path, dialog: str, **options) -> scene.SNode:
    for name, text in {"menudefinitions/one.dlg": dialog, "backgrounds/offsets.bkg": OFFSETS}.items():
        path = tmp_path / "game" / GUI / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    old = files.COldGui(gametree.loose_tree(tmp_path / "game"))
    return scene.build(old, old.dialog(GUI + "menudefinitions/one.dlg"), **options)


def _nodes(tmp_path: Path, body: str, **options) -> dict[str, scene.SNode]:
    return {node.name: node for node in _build(tmp_path, FRAME.format(body), **options).walk()}


def _entries(root: scene.SNode) -> dict[str, placed.SPlaced]:
    return {entry.node.name: entry for entry in placed.frame_of(root)}


@pytest.mark.parametrize(
    ("screen", "mode", "percent", "virtual"),
    [
        ((1920, 1080), 2, 100, (1920.0, 1080.0)),  # 1:1 from 1024 lines up
        ((1280, 720), 2, 100, (1820.0, 1024.0)),  # below: 1024 lines, whole numbers
        ((1920, 1080), 1, 100, (1820.0, 1024.0)),
        ((1920, 1080), 1, 80, (2275.0, 1280.0)),
        ((1920, 1080), 0, 100, (1920.0, 1080.0)),
        # the dump headers of the running game (2026-12-22, M1a-M3): the percentage acts in both modes
        ((1920, 1080), 2, 80, (2400.0, 1350.0)),
        ((1920, 1080), 2, 125, (1536.0, 864.0)),
        ((2560, 1440), 2, 80, (3200.0, 1800.0)),
        ((2560, 1440), 2, 125, (2048.0, 1152.0)),
        ((1920, 1080), 1, 125, (1456.0, 819.0)),
        ((2560, 1440), 1, 80, (2275.0, 1280.0)),
        ((2560, 1440), 1, 125, (1456.0, 819.0)),
        ((1600, 900), 2, 100, (1820.0, 1024.0)),
    ],
)
def test_the_virtual_screen_follows_the_scale_mode(screen, mode, percent, virtual):
    assert placing.screen_space(*screen, mode, percent) == virtual


@pytest.mark.parametrize(
    ("virtual", "half_x", "whole_x", "half_y", "whole_y"),
    [((2400, 1350), 560, 1120, 163, 326), ((1536, 864), 128, 256, -80, -160), ((1820, 1024), 270, 540, 0, 0)],
)
def test_the_anchor_shares_are_the_virtual_screens_surplus_over_the_reference_space(
    virtual, half_x, whole_x, half_y, whole_y
):
    """The header's anchor offsets: half and the whole of the growth, negative where the screen is smaller."""
    grown_x, grown_y = virtual[0] - 1280.0, virtual[1] - 1024.0
    assert placing.anchor_shift(0, grown_x) == half_x and placing.anchor_shift(2, grown_x) == whole_x
    assert placing.anchor_shift(0, grown_y) == pytest.approx(half_y, abs=0.5)
    assert placing.anchor_shift(2, grown_y) == whole_y


@pytest.mark.parametrize(
    ("anchors", "rect"),
    [
        ((1, 1, 1, 1), (900.0, 700.0, 380.0, 324.0)),
        ((2, 2, 2, 2), (1540.0, 756.0, 380.0, 324.0)),  # both edges keep their distance from the far screen edge
        ((1, 2, 1, 1), (900.0, 700.0, 1020.0, 324.0)),  # each edge on its own: the frame stretches
        ((0, 0, 0, 0), (1220.0, 728.0, 380.0, 324.0)),  # its place around the centre
    ],
)
def test_a_frames_edge_anchors_move_each_edge(tmp_path, anchors, rect):
    names = ("LEFTHORIZONTAL", "RIGHTHORIZONTAL", "TOPVERTICAL", "BOTTOMVERTICAL")
    written = "".join(
        f"<ALIGNMENT_{name}>{value}</ALIGNMENT_{name}>" for name, value in zip(names, anchors, strict=True)
    )
    dialog = f"<FRAME><PATHID>F</PATHID><EXTENT><LEFT>900</LEFT><TOP>700</TOP><WIDTH>380</WIDTH><HEIGHT>324</HEIGHT></EXTENT>{written}</FRAME>"
    assert _build(tmp_path, dialog, screen=(1920.0, 1080.0)).rect == rect


@pytest.mark.parametrize("screen", [(1920.0, 1080.0), (2560.0, 1440.0), (1280.0, 1024.0)])
@pytest.mark.parametrize("anchor", [0, 1, 2])
def test_the_anchor_shift_is_what_the_placing_gives_a_frame_on_both_axes(tmp_path, screen, anchor):
    """``anchor_shift`` is the rule ``place_frame`` applies, and the one the UI build's panels use to hang from an edge
    (``ui.dialogs2070.screen_place``): the same share of the growth over 1280 x 1024, left and top alike."""
    written = "".join(f"<ALIGNMENT_{name}>{anchor}</ALIGNMENT_{name}>" for name in ("LEFTHORIZONTAL", "TOPVERTICAL"))
    dialog = f"<FRAME><PATHID>F</PATHID><EXTENT><LEFT>900</LEFT><TOP>700</TOP><WIDTH>380</WIDTH><HEIGHT>324</HEIGHT></EXTENT>{written}</FRAME>"
    rect = _build(tmp_path, dialog, screen=screen).rect
    assert rect[0] == pytest.approx(900 + placing.anchor_shift(anchor, screen[0] - 1280))
    assert rect[1] == pytest.approx(700 + placing.anchor_shift(anchor, screen[1] - 1024))


def test_no_anchor_stays_and_the_shares_are_none_half_and_whole():
    assert [placing.anchor_shift(a, 640.0) for a in (None, "", 1, "1", 0, 2)] == [0.0, 0.0, 0.0, 0.0, 320.0, 640.0]


def test_a_client_area_is_less_the_backgrounds_offsets_and_the_paddings_times_the_scale(tmp_path):
    background = "<BACKGROUND>data/config/gui/backgrounds/offsets.bkg</BACKGROUND>"
    pads = "<PADDINGLEFT>2</PADDINGLEFT><PADDINGTOP>4</PADDINGTOP><PADDINGBOTTOM>6</PADDINGBOTTOM>"
    fill = "<LAYOUTMODEH>1</LAYOUTMODEH><LAYOUTMODEV>1</LAYOUTMODEV>"
    inner = _widget("PANEL", "IN", (0, 0, 5, 5), fill)
    nodes = _nodes(tmp_path, _widget("PANEL", "P", (100, 50, 200, 100), background + pads, inner))
    assert nodes["IN"].rect == (100 + 12.0, 50 + 24.0, 200 - 12 - 6.0, 100 - 24 - 10.0)
    half = background + pads + "<SCALEX>0.5</SCALEX><SCALEY>0.5</SCALEY>"
    scaled = _nodes(tmp_path, _widget("PANEL", "P", (100, 50, 200, 100), half, inner))
    assert scaled["IN"].rect == (106.0, 62.0, 200 - 9.0, 100 - 17.0)


def test_the_layout_modes_put_a_widget_against_its_parents_edge_whatever_its_own_place(tmp_path):
    def child(name: str, horizontal: int, vertical: int, more: str = "") -> str:
        modes = f"<LAYOUTMODEH>{horizontal}</LAYOUTMODEH><LAYOUTMODEV>{vertical}</LAYOUTMODEV>"
        return _widget("PANEL", name, (7, 9, 40, 20), modes + more)

    body = (
        child("NEAR", 2, 2)
        + child("FAR", 4, 4)
        + child("MID", 3, 3)
        + child("FILL", 1, 1)
        + child("CAPPED", 1, 0, "<MAXSIZE>100; 0</MAXSIZE>")
    )
    nodes = _nodes(tmp_path, body)
    assert nodes["NEAR"].rect[:2] == (0.0, 0.0)
    assert nodes["FAR"].rect[:2] == (360.0, 280.0)
    assert nodes["MID"].rect[:2] == (180.0, 140.0)
    assert nodes["FILL"].rect == (0.0, 0.0, 400.0, 300.0)
    assert nodes["CAPPED"].rect == (0.0, 9.0, 100.0, 20.0)  # held by MAXSIZE


def _box(props: str, count: int = 3, size: tuple = (40, 20)) -> str:
    kids = "".join(_widget("PANEL", f"K{i}", (0, 0, *size)) for i in range(count))
    return _widget("BOXLAYOUT", "B", (10, 10, 100, 200), "<XSPACE>3</XSPACE><YSPACE>5</YSPACE>" + props, kids)


def _places(tmp_path: Path, props: str, count: int = 3, size: tuple = (40, 20)) -> list:
    nodes = _nodes(tmp_path, _box(props, count, size))
    return [nodes[f"K{i}"].rect[:2] for i in range(count)]


def test_a_box_fills_from_the_right_or_the_bottom_in_the_same_order(tmp_path):
    column = "<LINE_ORDER>0</LINE_ORDER>"
    assert _places(tmp_path, column + "<TOP_TO_BOTTOM>0</TOP_TO_BOTTOM>", 2) == [(10.0, 190.0), (10.0, 165.0)]
    row = "<LINE_ORDER>1</LINE_ORDER>"
    assert _places(tmp_path, row + "<LEFT_TO_RIGHT>0</LEFT_TO_RIGHT>", 2) == [(70.0, 10.0), (27.0, 10.0)]


def test_a_wrapping_box_breaks_where_the_next_child_would_cross_it_whatever_the_count(tmp_path):
    rows = "<LINE_ORDER>0</LINE_ORDER><BOXLAYOUT_BEHAVIOUR>1</BOXLAYOUT_BEHAVIOUR>"
    assert _places(tmp_path, rows) == [(10.0, 10.0), (53.0, 10.0), (10.0, 35.0)]  # 40 + 3 + 40 fits in 100, a third not
    columns = "<LINE_ORDER>1</LINE_ORDER><BOXLAYOUT_BEHAVIOUR>1</BOXLAYOUT_BEHAVIOUR>"
    assert _places(tmp_path, columns, size=(40, 90)) == [(10.0, 10.0), (10.0, 105.0), (53.0, 10.0)]


@pytest.mark.parametrize(("orientation", "size"), [("0", (68.0, 80.0)), ("1", (90.0, 43.0)), ("2", (68.0, 43.0))])
def test_autosize_takes_the_axes_its_orientation_names_from_the_children_without_a_mode(tmp_path, orientation, size):
    background = "<BACKGROUND>data/config/gui/backgrounds/offsets.bkg</BACKGROUND>"
    grows = f"<AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>{orientation}</AUTOSIZEORIENTATION>" + background
    kids = (
        _widget("PANEL", "A", (-2, -3, 30, 10))  # a negative place counts by its distance
        + _widget("PANEL", "B", (20, 2, 30, 14))
        + _widget("PANEL", "MODE", (0, 0, 300, 300), "<LAYOUTMODEH>4</LAYOUTMODEH><LAYOUTMODEV>4</LAYOUTMODEV>")
    )
    node = _nodes(tmp_path, _widget("PANEL", "P", (0, 0, 90, 80), grows, kids))["P"]
    # content 52 x 19 plus the background's margins 10 + 6 and 20 + 4
    assert node.rect[2:] == size


def test_autosize_with_another_alignment_leaves_the_edges(tmp_path):
    grows = "<AUTOSIZE>1</AUTOSIZE><AUTOSIZEALIGN_HORIZONTAL>2</AUTOSIZEALIGN_HORIZONTAL>"
    node = _nodes(tmp_path, _widget("PANEL", "P", (5, 5, 90, 80), grows, _widget("PANEL", "A", (0, 0, 30, 10))))["P"]
    assert node.rect == (5.0, 5.0, 90.0, 80.0)


def test_autosize_of_nothing_is_nothing_and_takes_no_margins(tmp_path):
    """Measured in the game, 2026-12-21: a box of hidden children, a panel of none and one whose only child is 0 wide
    are 0 long on the autosize axes, whatever their padding; only the bounds hold."""
    pads = "<PADDINGLEFT>4</PADDINGLEFT><PADDINGTOP>2</PADDINGTOP><PADDINGRIGHT>3</PADDINGRIGHT>"
    grows = AUTOSIZE_BOTH + pads
    body = (
        _widget("PANEL", "HIDDEN", (0, 0, 50, 50), grows, _widget("PANEL", "H", (0, 0, 30, 10), "<VISIBLE>0</VISIBLE>"))
        + _widget("PANEL", "EMPTY", (0, 60, 50, 50), grows)
        + _widget("PANEL", "THIN", (0, 120, 50, 50), grows, _widget("PANEL", "T", (0, 0, 0, 0)))
        + _widget("PANEL", "HELD", (0, 180, 50, 50), grows + "<MINSIZE>10; 0</MINSIZE>")
        + _widget("PANEL", "FULL", (0, 240, 50, 50), grows, _widget("PANEL", "F", (0, 0, 20, 10)))
    )
    nodes = _nodes(tmp_path, body)
    assert [nodes[name].rect[2:] for name in ("HIDDEN", "EMPTY", "THIN")] == [(0.0, 0.0)] * 3
    assert nodes["HELD"].rect[2:] == (10.0, 0.0)
    assert nodes["FULL"].rect[2:] == (27.0, 12.0)


def test_a_box_that_stacks_from_the_bottom_and_autosizes_stacks_in_the_size_it_takes(tmp_path):
    """Measured in the game, 2026-12-21 (the home page's check list): the first child stands at the bottom of the
    box's own fitted height, not at the bottom of its stored one."""
    column = "<LINE_ORDER>0</LINE_ORDER><TOP_TO_BOTTOM>0</TOP_TO_BOTTOM>"
    nodes = _nodes(tmp_path, _box(column + "<AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>1</AUTOSIZEORIENTATION>", 2))
    assert nodes["B"].rect[2:] == (100.0, 45.0)
    assert [nodes[f"K{i}"].rect[:2] for i in range(2)] == [(10.0, 35.0), (10.0, 10.0)]


def test_a_far_edge_mode_follows_a_client_area_narrower_than_its_margins(tmp_path):
    """Measured in the game, 2026-12-21 (the info bar's resource strip): a parent of 0 width with a right margin of 4
    leaves an area of -4, and a child against the far edge stands at -4 less its width."""
    child = "<LAYOUTMODEH>4</LAYOUTMODEH>"
    inner = _widget("PANEL", "C", (0, 0, 50, 10), child) + _widget(
        "PANEL", "FILL", (0, 20, 5, 10), "<LAYOUTMODEH>1</LAYOUTMODEH>"
    )
    nodes = _nodes(tmp_path, _widget("PANEL", "P", (100, 0, 0, 30), "<PADDINGRIGHT>4</PADDINGRIGHT>", inner))
    assert nodes["C"].rect[0] == 100.0 - 4.0 - 50.0
    assert nodes["FILL"].rect[2] == 0.0


def test_a_card_page_without_a_stored_size_takes_the_cards(tmp_path):
    page = "<PANEL><PATHID>PAGE</PATHID><EXTENT><LEFT>2</LEFT></EXTENT></PANEL>"
    nodes = _nodes(tmp_path, _widget("CARDLAYOUT", "C", (10, 10, 100, 50), "", page))
    assert nodes["PAGE"].rect == (12.0, 10.0, 100.0, 50.0)


def test_a_child_is_cut_to_its_parents_client_area_unless_its_clipping_is_off(tmp_path):
    background = "<BACKGROUND>data/config/gui/backgrounds/offsets.bkg</BACKGROUND>"
    free = "<CLIPPINGDISABLED>1</CLIPPINGDISABLED>"
    kids = _widget("PANEL", "CUT", (0, 0, 500, 500), "", _widget("PANEL", "DEEP", (0, 0, 900, 900))) + _widget(
        "PANEL", "FREE", (0, 0, 500, 500), free
    )
    entries = _entries(_build(tmp_path, FRAME.format(_widget("PANEL", "P", (100, 50, 200, 100), background, kids))))
    area = (110.0, 70.0, 184.0, 76.0)
    assert entries["CUT"].clip == area and entries["DEEP"].clip == area
    assert entries["FREE"].clip == entries["P"].clip == (0.0, 0.0, 400.0, 300.0)  # what its parent got
    assert entries["F"].clip is None


def test_an_effect_panels_subtree_is_cut_by_the_panels_clip_only(tmp_path):
    kids = _widget("PANEL", "IN", (0, 0, 20, 20), "", _widget("PANEL", "DEEP", (0, 0, 900, 900)))
    entries = _entries(_build(tmp_path, FRAME.format(_widget("EFFECTPANEL", "E", (100, 50, 10, 10), "", kids))))
    assert entries["IN"].clip == entries["E"].clip == entries["DEEP"].clip == (0.0, 0.0, 400.0, 300.0)


def test_alpha_scale_and_rotation_apply_to_a_widget_and_what_it_holds(tmp_path):
    outer = "<ALPHA>0.5</ALPHA><SCALEX>0.5</SCALEX><SCALEY>0.5</SCALEY><SCALECENTER>1</SCALECENTER>"
    kids = _widget("PANEL", "IN", (0, 0, 100, 100), "<ALPHA>0.5</ALPHA>")
    corner = "<SCALEX>0.5</SCALEX><SCALEY>0.5</SCALEY>"
    turned = _widget("PANEL", "T", (0, 200, 40, 10), "<ROTATION>90</ROTATION>")
    body = (
        _widget("PANEL", "P", (100, 100, 100, 100), outer, kids)
        + _widget("PANEL", "C", (0, 0, 40, 40), corner)
        + turned
    )
    root = _build(tmp_path, FRAME.format(body))
    entries = _entries(root)
    assert entries["P"].drawn == (125.0, 125.0, 50.0, 50.0)  # about its centre
    assert entries["IN"].drawn == (125.0, 125.0, 50.0, 50.0) and entries["IN"].alpha == 0.25
    assert entries["IN"].scale == (0.5, 0.5) and entries["IN"].rect == (100.0, 100.0, 100.0, 100.0)
    assert entries["C"].drawn == (0.0, 0.0, 20.0, 20.0)  # without SCALECENTER: from its top left
    assert entries["T"].rotation == 90.0 and entries["T"].drawn == pytest.approx((15.0, 185.0, 10.0, 40.0))


def test_the_draw_order_is_each_widget_before_its_children_by_zorder_without_the_hidden(tmp_path):
    kids = _widget("PANEL", "TOP", (0, 0, 10, 10), "<ZORDER>2</ZORDER>") + _widget(
        "PANEL", "LOW", (0, 0, 10, 10), "<ZORDER>1</ZORDER>", _widget("PANEL", "IN", (0, 0, 5, 5))
    )
    hidden = _widget("PANEL", "GONE", (0, 0, 10, 10), "<VISIBLE>0</VISIBLE>", _widget("PANEL", "ITS", (0, 0, 5, 5)))
    root = _build(tmp_path, FRAME.format(kids + hidden))
    entries = placed.frame_of(root)
    assert [(entry.node.name, entry.order) for entry in entries] == [("F", 0), ("LOW", 1), ("IN", 2), ("TOP", 3)]
    assert placed.pick(entries, 2, 2).name == "TOP" and placed.pick(entries, 399, 299).name == "F"
    assert placed.pick(entries, 500, 500) is None
    assert placed.LAYERS == ("background", "focus", "icon", "text", "overlay")


def test_frames_stack_by_zorder(tmp_path):
    def frame(name: str, order: int) -> scene.SNode:
        return _build(tmp_path, f"<FRAME><PATHID>{name}</PATHID><ZORDER>{order}</ZORDER></FRAME>")

    assert [root.name for root in placed.stack([frame("B", 10), frame("A", -1)])] == ["A", "B"]


@pytest.mark.parametrize(("value", "size"), [("1", (150.0, 18.0)), ("2", (80.0, 18.0)), ("3", (150.0, 20.0))])
def test_a_label_takes_the_axes_of_its_text_that_resizeparentwindow_names(tmp_path, value, size):
    label = _widget(
        "LABEL",
        "NAME",
        (5, 0, 80, 20),
        f"<TEXT>a name</TEXT><TEXTSETTING><RESIZEPARENTWINDOW>{value}</RESIZEPARENTWINDOW></TEXTSETTING>",
    )
    nodes = _nodes(
        tmp_path,
        _widget("PANEL", "BOX", (10, 0, 100, 30), AUTOSIZE_BOTH, label),
        measure=lambda text, font, width, style: (150.0, 18.0),
    )
    assert nodes["NAME"].rect[2:] == size
    assert nodes["BOX"].rect[2:] == (5.0 + size[0], size[1])  # the parent's autosize follows the label


def test_a_label_sizes_only_a_parent_that_autosizes(tmp_path):
    """Measured in the game, 2026-12-21: the quick-start buttons of the home page keep their stored 352 x 56 whatever
    their description label's text; a parent that autosizes follows it."""
    label = _widget(
        "LABEL",
        "NAME",
        (5, 0, 80, 20),
        "<TEXT>a name</TEXT><TEXTSETTING><RESIZEPARENTWINDOW>1</RESIZEPARENTWINDOW></TEXTSETTING>",
    )
    nodes = _nodes(
        tmp_path,
        _widget("PANEL", "STORED", (10, 0, 100, 30), "", label)
        + _widget("PANEL", "GROWS", (10, 100, 100, 30), AUTOSIZE_BOTH, label.replace("NAME", "NAME2")),
        measure=lambda text, font, width, style: (150.0, 18.0),
    )
    assert nodes["NAME"].rect[2:] == (150.0, 18.0)
    assert nodes["STORED"].rect[2:] == (100.0, 30.0)
    assert nodes["GROWS"].rect[2:] == (155.0, 18.0)


def test_the_largest_of_several_labels_sizes_an_autosize_parent_not_the_last(tmp_path):
    setting = "<TEXTSETTING><RESIZEPARENTWINDOW>1</RESIZEPARENTWINDOW></TEXTSETTING>"
    labels = _widget("LABEL", "WIDE", (0, 0, 80, 20), "<TEXT>wide</TEXT>" + setting) + _widget(
        "LABEL", "NARROW", (0, 0, 80, 20), "<TEXT>narrow</TEXT>" + setting
    )
    nodes = _nodes(
        tmp_path,
        _widget("PANEL", "BOX", (10, 0, 100, 30), AUTOSIZE_BOTH, labels),
        measure=lambda text, font, width, style: (150.0, 40.0) if text == "wide" else (90.0, 25.0),
    )
    assert nodes["BOX"].rect[2:] == (150.0, 40.0)


def test_a_placing_that_still_moves_in_its_last_pass_says_so(tmp_path):
    settled = _build(tmp_path, FRAME.format(_widget("PANEL", "P", (0, 0, 10, 10))))
    assert settled.is_settled
    label = _widget("LABEL", "L", (0, 0, 10, 10), "<TEXT>grows</TEXT><TEXTSETTING><RESIZEPARENTWINDOW>1</RESIZEPARENTWINDOW></TEXTSETTING>")  # fmt: skip
    sizes = iter(range(20, 2000, 7))
    moving = _build(tmp_path, FRAME.format(label), measure=lambda *_: (float(next(sizes)), 10.0))
    assert not moving.is_settled


def test_a_widget_is_looked_up_in_the_state_a_fill_plan_gives_it(tmp_path):
    states = OFFSETS.replace(
        "</i></BackgroundInfo>",
        "</i><i><LayoutName>Checked</LayoutName><m_XSize>1</m_XSize><m_YSize>1</m_YSize><IconList/></i></BackgroundInfo>",
    )
    (tmp_path / "game" / GUI / "backgrounds").mkdir(parents=True)
    (tmp_path / "game" / GUI / "backgrounds/two.bkg").write_text(states, encoding="utf-8")
    background = "<BACKGROUND>data/config/gui/backgrounds/two.bkg</BACKGROUND>"
    body = _widget("BUTTON", "ON", (0, 0, 10, 10), background + "<FILLSTATE>Checked</FILLSTATE>") + _widget(
        "BUTTON", "OFF", (0, 0, 10, 10), background
    )
    nodes = _nodes(tmp_path, body)
    assert nodes["ON"].look.name == "Checked" and nodes["OFF"].look.name == "Normal"


def test_the_design_size_placing_keeps_a_widgets_stored_place_where_the_games_snaps_it(tmp_path):
    far = _widget("PANEL", "FAR", (7, 9, 40, 20), "<LAYOUTMODEH>4</LAYOUTMODEH>")
    root = _build(tmp_path, FRAME.format(far))
    old = files.COldGui(gametree.loose_tree(tmp_path / "game"))
    design = scene.build_design(old, old.dialog(GUI + "menudefinitions/one.dlg"))
    assert root.children[0].rect == (360.0, 9.0, 40.0, 20.0)
    assert design.children[0].rect == (7.0, 9.0, 40.0, 20.0)


def test_the_page_lays_a_widgets_text_out_in_its_client_area(qt, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QImage, QPainter

    from annotoolbox.uiedit.oldstage import CAtlases, CStage

    app = qt
    pads = "<TEXT>Load</TEXT><PADDINGLEFT>30</PADDINGLEFT><PADDINGRIGHT>10</PADDINGRIGHT>"
    flat = "<TEXT>flat</TEXT>"
    root = _build(
        tmp_path,
        FRAME.format(_widget("BUTTON", "B", (10, 10, 100, 20), pads) + _widget("LABEL", "L", (0, 50, 40, 0), flat)),
    )
    stage = CStage(CAtlases(gametree.loose_tree(tmp_path / "game")))
    boxes = {}
    monkeypatch.setattr(stage, "_text", lambda _builder, _placing, node, box: boxes.update({node.name: box}))
    stage.set_root(root)
    image = QImage(400, 300, QImage.Format.Format_ARGB32)
    painter = QPainter(image)
    stage.draw_into(painter, is_bare=True)
    painter.end()
    app.processEvents()
    assert boxes == {"B": (40.0, 10.0, 60.0, 20.0), "L": (0.0, 50.0, 40.0, 1.0)}


def test_a_dialog_is_placed_from_its_templates_in_its_clients_area(tree):
    old = files.COldGui(tree)
    root = scene.build(old, old.dialog(GUI + "menudefinitions/test.dlg"))
    assert root.is_visible and root.rect == (10.0, 20.0, 400.0, 300.0)  # a frame is shown when the game opens it
    ok = next(n for n in root.walk() if n.name == "OK")
    assert ok.rect == (10 + 5 + 2, 20 + 6 + 3, 100.0, 20.0)  # the template's size, inside the frame's client area
    assert ok.text == "Start" and root.look is not None and root.look.offsets == (5, 6, 5, 4)
    assert not next(n for n in root.walk() if n.name == "HIDDEN").is_visible
    assert pick_at(root, 20, 40) is ok and pick_at(root, 1, 1) is None


def test_a_box_layout_stacks_its_children_and_a_card_layout_shows_one_page(tree):
    old = files.COldGui(tree)
    root = scene.build(old, old.dialog(GUI + "menudefinitions/test.dlg"))
    box = {n.name: n.rect for n in root.walk() if n.name in "ABC"}
    cx, cy = 10 + 5, 20 + 6 + 100
    assert box["A"][:2] == (cx, cy) and box["B"][:2] == (cx + 30 + 4, cy)  # two to a line, 4 apart
    assert box["C"][:2] == (cx, cy + 12 + 6)  # the next line below the taller of the first
    pages = {n.name: n.is_visible for n in root.walk() if n.name in ("P1", "P2")}
    assert pages == {"P1": False, "P2": True}  # both stored visible: the last one added stays current


def test_autosize_is_bounded_and_can_grow_upwards(styled):
    old, dialog = styled
    grows = next(w for w in dialog.walk() if w.path_id == "GROWS")
    grows.props["PADDINGBOTTOM"], grows.props["AUTOSIZEALIGN_VERTICAL"] = "50", "1"
    node = next(n for n in scene.build(old, dialog).walk() if n.name == "GROWS")
    assert node.rect[3] == 60.0 and node.rect[1] == 100.0 + 10.0 - 60.0  # MAXSIZE, the bottom kept


WIDE = """<FRAME><PATHID>F</PATHID><LAYOUTMODEH>1</LAYOUTMODEH><LAYOUTMODEV>1</LAYOUTMODEV>
<EXTENT><WIDTH>100</WIDTH><HEIGHT>50</HEIGHT></EXTENT>
<PANEL><PATHID>RIGHT</PATHID><LAYOUTMODEH>4</LAYOUTMODEH><EXTENT><LEFT>1200</LEFT><WIDTH>80</WIDTH></EXTENT></PANEL>
<PANEL><PATHID>MID</PATHID><LAYOUTMODEH>3</LAYOUTMODEH><EXTENT><LEFT>600</LEFT><WIDTH>80</WIDTH></EXTENT></PANEL>
<PANEL><PATHID>FILL</PATHID><LAYOUTMODEH>1</LAYOUTMODEH><EXTENT><LEFT>10</LEFT><WIDTH>1260</WIDTH></EXTENT></PANEL>
<PANEL><PATHID>STAY</PATHID><EXTENT><LEFT>10</LEFT><WIDTH>80</WIDTH></EXTENT></PANEL></FRAME>"""


def test_a_wider_screen_moves_and_stretches_by_the_modes(tmp_path):
    same = placed_nodes(tmp_path, WIDE)
    assert same["F"].rect[2] == 1280.0 and same["RIGHT"].rect[0] == 1200.0  # the reference: as stored
    wide = placed_nodes(tmp_path, WIDE, screen=scene.SCREENS["16:9"])
    grown = 1820.0 - 1280.0
    assert wide["F"].rect == (0.0, 0.0, 1820.0, 1024.0)
    assert wide["RIGHT"].rect[0] == 1200.0 + grown and wide["MID"].rect[0] == 600.0 + grown / 2
    assert wide["FILL"].rect[::2] == (0.0, 1280.0 + grown) and wide["STAY"].rect[0] == 10.0  # fill: all of it
    corner = WIDE.replace("<LAYOUTMODEH>1</LAYOUTMODEH><LAYOUTMODEV>1</LAYOUTMODEV>",
                          "<ALIGNMENT_LEFTHORIZONTAL>2</ALIGNMENT_LEFTHORIZONTAL>"
                          "<ALIGNMENT_RIGHTHORIZONTAL>2</ALIGNMENT_RIGHTHORIZONTAL>", 1)  # fmt: skip
    pinned = placed_nodes(tmp_path, corner.replace("<WIDTH>100</WIDTH>", "<LEFT>900</LEFT><WIDTH>380</WIDTH>", 1),
                     screen=scene.SCREENS["16:9"])  # fmt: skip
    assert pinned["F"].rect[:3] == (900.0 + grown, 0.0, 380.0)  # fixed to the right edge of the screen


def test_an_instance_is_drawn_with_its_component(tmp_path):
    custom = """<FRAME><PATHID>LIB</PATHID><CUSTOM><PATHID>WARE</PATHID><UNIQUEID>7</UNIQUEID>
<EXTENT><WIDTH>60</WIDTH><HEIGHT>40</HEIGHT></EXTENT><PANEL><PATHID>WARE_ICON</PATHID>
<EXTENT><LEFT>2</LEFT><TOP>3</TOP><WIDTH>20</WIDTH><HEIGHT>20</HEIGHT></EXTENT></PANEL></CUSTOM></FRAME>"""
    nodes = placed_nodes(
        tmp_path,
        """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<INSTANCE><PATHID>W1</PATHID><STRUCTTEMPLATEREF>7</STRUCTTEMPLATEREF><EXTENT><LEFT>100</LEFT><TOP>50</TOP></EXTENT>
<PANEL><PATHID>OWN</PATHID></PANEL></INSTANCE></FRAME>""",
        {"menudefinitions/__custom_windows.dlg": custom},
    )
    assert nodes["W1"].rect == (100.0, 50.0, 60.0, 40.0)  # the component's size, the instance's place
    assert nodes["WARE_ICON"].rect[:2] == (102.0, 53.0) and [c.name for c in nodes["W1"].children] == [
        "WARE_ICON", "OWN"]  # fmt: skip


def test_a_label_resizes_its_parent_to_its_text(tmp_path):
    nodes = placed_nodes(tmp_path, """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<PANEL><PATHID>BOX</PATHID><AUTOSIZE>1</AUTOSIZE><EXTENT><LEFT>10</LEFT><WIDTH>100</WIDTH><HEIGHT>30</HEIGHT></EXTENT>
<LABEL><PATHID>NAME</PATHID><TEXT>a longer name</TEXT><TEXTSETTING><RESIZEPARENTWINDOW>1</RESIZEPARENTWINDOW>
</TEXTSETTING><EXTENT><LEFT>5</LEFT><WIDTH>80</WIDTH><HEIGHT>20</HEIGHT></EXTENT></LABEL></PANEL></FRAME>""",
                    measure=lambda text, font, width, style: (150.0, 18.0))  # fmt: skip
    assert nodes["NAME"].rect[2:] == (150.0, 18.0)  # both axes: 1
    assert nodes["BOX"].rect[2] == 5.0 + 150.0  # the label's place and its text: the parent's autosize follows
    w, h = scene.estimate("one two", None, 0.0)
    assert w > 0 and h == 14.0 * 1.25 and scene.estimate("one two three four", None, 30.0)[1] > h


def test_a_box_with_the_default_order_is_a_row_and_one_with_line_order_0_stacks_lines(tmp_path):
    """Read from 2070's data: the tab bars (order 1, count 1, 0 apart) are rows; the options page's two-column boxes
    (order 0, count 2) fill a line of two and then the next; a category list (order 0, count 1) is a column."""

    def box(name: str, order: str, count: int) -> str:
        kids = "".join(f"<PANEL><PATHID>{name}{i}</PATHID><EXTENT><WIDTH>40</WIDTH><HEIGHT>20</HEIGHT></EXTENT></PANEL>"
                       for i in range(4))  # fmt: skip
        return (f"<BOXLAYOUT><PATHID>{name}</PATHID><XSPACE>3</XSPACE><YSPACE>5</YSPACE>{order}"
                f"<LINECOLUMNCOUNT>{count}</LINECOLUMNCOUNT><EXTENT><LEFT>10</LEFT><TOP>10</TOP><WIDTH>300</WIDTH>"
                f"<HEIGHT>200</HEIGHT></EXTENT>{kids}</BOXLAYOUT>")  # fmt: skip

    for name, order, count, want in (
        ("T", "", 1, [(10, 10), (53, 10), (96, 10), (139, 10)]),
        ("G", "<LINE_ORDER>0</LINE_ORDER>", 2, [(10, 10), (53, 10), (10, 35), (53, 35)]),
        ("L", "<LINE_ORDER>0</LINE_ORDER>", 1, [(10, 10), (10, 35), (10, 60), (10, 85)]),
    ):
        nodes = placed_nodes(tmp_path, f"<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>"
                                  f"{box(name, order, count)}</FRAME>")  # fmt: skip
        assert [nodes[f"{name}{i}"].rect[:2] for i in range(4)] == [(float(x), float(y)) for x, y in want]


def test_a_box_layout_starts_its_children_after_its_near_padding(tmp_path):
    """2070's info bar strip: PADDINGLEFT 30 is the slanted end of the background, the first button starts after it."""
    kids = "".join(f"<PANEL><PATHID>K{i}</PATHID><EXTENT><WIDTH>40</WIDTH><HEIGHT>20</HEIGHT></EXTENT></PANEL>"
                   for i in range(2))  # fmt: skip
    nodes = placed_nodes(tmp_path, "<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>"
                              "<BOXLAYOUT><PATHID>B</PATHID><XSPACE>3</XSPACE><PADDINGLEFT>30</PADDINGLEFT>"
                              "<PADDINGTOP>4</PADDINGTOP><EXTENT><LEFT>10</LEFT><TOP>10</TOP><WIDTH>300</WIDTH>"
                              f"<HEIGHT>100</HEIGHT></EXTENT>{kids}</BOXLAYOUT></FRAME>")  # fmt: skip
    assert nodes["K0"].rect[:2] == (40.0, 14.0) and nodes["K1"].rect[:2] == (83.0, 14.0)


def test_a_box_layout_stacks_a_child_at_the_size_its_autosize_gives(tmp_path):
    grows = ("<PANEL><PATHID>GROWS</PATHID><AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>1</AUTOSIZEORIENTATION>"
             "<EXTENT><WIDTH>50</WIDTH><HEIGHT>10</HEIGHT></EXTENT>"
             "<PANEL><PATHID>IN</PATHID><EXTENT><TOP>5</TOP><WIDTH>10</WIDTH><HEIGHT>35</HEIGHT></EXTENT></PANEL></PANEL>")  # fmt: skip
    nodes = placed_nodes(
        tmp_path,
        f"""<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<BOXLAYOUT><PATHID>BOX</PATHID><YSPACE>6</YSPACE><LINE_ORDER>0</LINE_ORDER><LINECOLUMNCOUNT>1</LINECOLUMNCOUNT>
<EXTENT><TOP>100</TOP><WIDTH>200</WIDTH><HEIGHT>200</HEIGHT></EXTENT>{grows}
<PANEL><PATHID>NEXT</PATHID><EXTENT><WIDTH>20</WIDTH><HEIGHT>8</HEIGHT></EXTENT></PANEL></BOXLAYOUT></FRAME>""",
    )
    assert nodes["GROWS"].rect[1:] == (100.0, 50.0, 40.0)  # its child's bottom
    assert nodes["NEXT"].rect[1] == 100.0 + 40.0 + 6.0  # below the grown size, not the stored 10
    assert nodes["IN"].rect[1] == 100.0 + 5.0  # moved with the panel the box placed


def test_a_widget_growing_upwards_takes_what_it_holds_along(styled):
    old, dialog = styled
    grows = next(w for w in dialog.walk() if w.path_id == "GROWS")
    grows.props["AUTOSIZEALIGN_VERTICAL"] = "1"
    nodes = {n.name: n for n in scene.build(old, dialog).walk()}
    top = nodes["GROWS"].rect[1]
    assert top == 100.0 + 10.0 - 45.0 and nodes["IN"].rect[1] == top + 20.0  # still 20 below the panel's top


def test_a_resizing_label_is_measured_in_its_class_and_stacked_at_its_measured_size(tmp_path):
    asked = []

    def measure(text, font, width, style):
        asked.append(style)
        return ((style.size if style is not None else 10.0) * len(text), 18.0)

    nodes = placed_nodes(tmp_path, """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<BOXLAYOUT><PATHID>BOX</PATHID><XSPACE>4</XSPACE>
<EXTENT><WIDTH>400</WIDTH><HEIGHT>50</HEIGHT></EXTENT>
<LABEL><PATHID>NAME</PATHID><TEXT>abcd</TEXT><TEXTSETTING><RESIZEPARENTWINDOW>1</RESIZEPARENTWINDOW>
<STYLESELECTOR>big</STYLESELECTOR></TEXTSETTING><EXTENT><WIDTH>20</WIDTH><HEIGHT>20</HEIGHT></EXTENT></LABEL>
<PANEL><PATHID>NEXT</PATHID><EXTENT><WIDTH>10</WIDTH><HEIGHT>10</HEIGHT></EXTENT></PANEL></BOXLAYOUT></FRAME>""",
                    {"textstyles.css": ".big { font-size: 30px; }"}, measure=measure)  # fmt: skip
    assert asked[0].size == 30.0 and nodes["NAME"].rect[2] == 120.0  # in the class's size, as the page draws it
    assert nodes["NEXT"].rect[0] == nodes["NAME"].rect[0] + 120.0 + 4.0  # after the measured label, not its 20


def test_the_children_follow_a_size_their_parents_autosize_gives_by_their_modes(tmp_path):
    nodes = placed_nodes(tmp_path, """<FRAME><PATHID>F</PATHID><EXTENT><WIDTH>400</WIDTH><HEIGHT>300</HEIGHT></EXTENT>
<PANEL><PATHID>CARD</PATHID><AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>1</AUTOSIZEORIENTATION>
<EXTENT><WIDTH>100</WIDTH><HEIGHT>60</HEIGHT></EXTENT>
<PANEL><PATHID>BACK</PATHID><LAYOUTMODEV>1</LAYOUTMODEV><EXTENT><WIDTH>100</WIDTH><HEIGHT>60</HEIGHT></EXTENT>
<PANEL><PATHID>EDGE</PATHID><LAYOUTMODEV>4</LAYOUTMODEV><EXTENT><TOP>50</TOP><WIDTH>5</WIDTH><HEIGHT>10</HEIGHT>
</EXTENT></PANEL></PANEL>
<PANEL><PATHID>TEXT</PATHID><EXTENT><WIDTH>80</WIDTH><HEIGHT>40</HEIGHT></EXTENT></PANEL>
<PANEL><PATHID>CLOSE</PATHID><LAYOUTMODEV>4</LAYOUTMODEV><EXTENT><TOP>45</TOP><WIDTH>10</WIDTH><HEIGHT>10</HEIGHT>
</EXTENT></PANEL>
<PANEL><PATHID>MID</PATHID><LAYOUTMODEV>3</LAYOUTMODEV><EXTENT><TOP>25</TOP><WIDTH>10</WIDTH><HEIGHT>10</HEIGHT>
</EXTENT></PANEL></PANEL></FRAME>""")  # fmt: skip
    assert nodes["CARD"].rect[3] == 40.0  # the text's extent: the background and the edge pieces do not make it
    assert nodes["BACK"].rect[3] == 40.0 and nodes["EDGE"].rect[1] == 50.0 - 20.0  # fill, and what it holds follows
    assert nodes["CLOSE"].rect[1] == 40.0 - 10.0 and nodes["MID"].rect[1] == (40.0 - 10.0) / 2  # snapped


def test_the_design_size_placing_stacks_a_box_from_its_right_edge_with_left_to_right_0(tmp_path):
    rows = _widget("PANEL", "A", (0, 0, 40, 20)) + _widget("PANEL", "B", (0, 0, 40, 20))
    box = _widget(
        "BOXLAYOUT", "BOX", (0, 0, 200, 100), "<LINE_ORDER>0</LINE_ORDER><LINECOLUMNCOUNT>20</LINECOLUMNCOUNT>", rows
    )
    box_mirrored = box.replace("<LINE_ORDER>", "<LEFT_TO_RIGHT>0</LEFT_TO_RIGHT><LINE_ORDER>")
    for name, text, first_is_left in (("a", box, True), ("b", box_mirrored, False)):
        _build(tmp_path / name, FRAME.format(text))
        old = files.COldGui(gametree.loose_tree(tmp_path / name / "game"))
        design = {n.name: n for n in scene.build_design(old, old.dialog(GUI + "menudefinitions/one.dlg")).walk()}
        assert (design["A"].rect[0] < design["B"].rect[0]) is first_is_left


def test_the_design_size_placing_mirrors_inside_the_paddings_and_in_the_size_an_autosizing_box_will_have(tmp_path):
    rows = _widget("PANEL", "A", (0, 0, 40, 20)) + _widget("PANEL", "B", (0, 0, 40, 20))
    base = "<LINE_ORDER>0</LINE_ORDER><LINECOLUMNCOUNT>20</LINECOLUMNCOUNT><LEFT_TO_RIGHT>0</LEFT_TO_RIGHT>"
    cases = {
        "padded": (
            "<PADDINGLEFT>10</PADDINGLEFT>",
            (160.0, 115.0),
        ),  # the padding stays on the left: 10 + 190 - rel - 40
        "fitted": ("<AUTOSIZE>1</AUTOSIZE><AUTOSIZEORIENTATION>2</AUTOSIZEORIENTATION>", (45.0, 0.0)),  # not 200 wide
    }
    for name, (extra, expected) in cases.items():
        text = FRAME.format(_widget("BOXLAYOUT", "BOX", (0, 0, 200, 100), base + extra, rows))
        _build(tmp_path / name, text)
        old = files.COldGui(gametree.loose_tree(tmp_path / name / "game"))
        design = {n.name: n for n in scene.build_design(old, old.dialog(GUI + "menudefinitions/one.dlg")).walk()}
        got = tuple(design[k].rect[0] - design["BOX"].rect[0] for k in ("A", "B"))
        assert got == expected, name
