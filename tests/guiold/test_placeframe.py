"""``guiold/placeframe``: a placed old dialog as the shared draw list, with no Qt. Synthetic pictures only."""

from __future__ import annotations

import math

import pytest

from annotoolbox.guiold import placeframe as pf
from annotoolbox.guiold.backgrounds import SItem, SWedge
from annotoolbox.guiold.color2070 import EShader, SPaint
from annotoolbox.guiold.files import STile
from annotoolbox.uicore.drawlist import SDrawItem, SPictureRef
from annotoolbox.uicore.matrices import apply, translate


def geometry(path: str):
    """Every picture is 32 x 16 pixels as the game has it (and as decoded, but for the replaced one)."""
    if path == "none.png":
        return None
    return ((64, 32), (32, 16)) if path == "big.png" else ((32, 16), (32, 16))


def test_a_cropped_picture_names_its_pixels_and_reads_back():
    name = pf.crop_name("a/b.png", (3, 4, 5, 6))
    assert pf.split_crop(name) == ("a/b.png", (3, 4, 5, 6)) and pf.split_crop("a/b.png") == ("a/b.png", None)


def test_a_source_counts_in_the_games_pixels_and_a_cell_by_its_number():
    assert pf.source_rect((4.0, 2.0, 8.0, 4.0), (64, 32), (32, 16)) == (8.0, 4.0, 16.0, 8.0)  # a replaced texture
    assert pf.source_rect((5.0, -1.0, 4.0, 4.0), (32, 16), (32, 16)) == (20.0, 0.0, 4.0, 4.0)  # 8 cells a row
    assert pf.source_rect((9.0, -1.0, 4.0, 4.0), (32, 16), (32, 16)) == (4.0, 4.0, 4.0, 4.0)
    assert pf.source_rect((0.0, 0.0, 0.0, 4.0), (32, 16), (32, 16)) is None
    assert pf.aligned((1.5, 2.25, 3.0, 2.0)) == (1, 2, 4, 3)


def test_a_quad_is_a_part_of_its_picture_placed_by_the_widgets_matrix():
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    placing = pf.SPlacing(matrix=(2.0, 0.0, 0.0, 2.0, 10.0, 20.0), alpha=0.5, clip=(0.0, 0.0, 50.0, 60.0), owner=7)
    builder.quads(placing, [SItem("a.png", (8.0, 4.0, 16.0, 8.0), (3.0, 5.0, 6.0, 4.0))])
    (item,) = builder.frame().items
    assert item.kind == "image" and item.size == (6.0, 4.0) and item.alpha == 0.5 and item.owner == 7
    assert apply(item.matrix, 0, 0) == (16.0, 30.0)  # (3, 5) doubled, then moved
    assert item.uv.matrix == (0.5, 0.0, 0.0, 0.5, 0.25, 0.25) and item.picture == SPictureRef("a.png", pf.ORIGIN)
    assert item.clips[0].size == (50.0, 60.0) and not item.effects


def test_a_part_past_the_pictures_edge_is_cut_and_its_box_shrinks_in_proportion():
    assert pf.inside_image((24.0, 8.0, 16.0, 16.0), (0.0, 0.0, 32.0, 32.0), (32, 16)) == (
        (24.0, 8.0, 8.0, 8.0),
        (0.0, 0.0, 16.0, 16.0),
    )  # the right and the bottom half lie outside
    assert pf.inside_image((-4.0, 0.0, 8.0, 8.0), (10.0, 0.0, 16.0, 16.0), (32, 16)) == (
        (0.0, 0.0, 4.0, 8.0),
        (18.0, 0.0, 8.0, 16.0),
    )  # the left half: the box starts later
    assert pf.inside_image((40.0, 0.0, 8.0, 8.0), (0.0, 0.0, 8.0, 8.0), (32, 16)) is None
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    builder.quads(pf.SPlacing(), [SItem("a.png", (24.0, 8.0, 16.0, 16.0), (0.0, 0.0, 32.0, 32.0))])
    (item,) = builder.frame().items
    assert item.size == (16.0, 16.0) and item.uv.matrix == (0.25, 0.0, 0.0, 0.5, 0.75, 0.5)  # inside the picture


def test_a_mirrored_quad_turns_about_its_own_middle():
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    builder.quads(pf.SPlacing(), [SItem("a.png", (0.0, 0.0, 8.0, 8.0), (10.0, 0.0, 8.0, 4.0), is_flipped_x=True)])
    (item,) = builder.frame().items
    assert apply(item.matrix, 0, 0) == (18.0, 0.0) and apply(item.matrix, 1, 0) == (17.0, 0.0)


def test_a_tinted_quad_is_cut_to_the_whole_pixels_around_its_part_and_carries_the_tint():
    paint = SPaint(EShader.ICON, (0.5, 1.0, 1.0))
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    builder.quads(pf.SPlacing(), [SItem("big.png", (1.0, 1.0, 3.0, 2.0), (0.0, 0.0, 6.0, 4.0), paint)])
    (item,) = builder.frame().items
    assert pf.split_crop(item.picture.name) == ("big.png", (2, 2, 6, 4))
    assert item.effects == {pf.COLOR_OPERATION: {"paint": paint}} and item.uv.matrix == (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def test_a_quad_of_a_picture_that_cannot_be_read_or_has_no_size_is_left_out():
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    builder.quads(
        pf.SPlacing(), [SItem("none.png", (0, 0, 8, 8), (0, 0, 8, 8)), SItem("a.png", (0, 0, 8, 8), (0, 0, 0, 8))]
    )
    assert builder.frame().items == []


def test_a_quad_past_the_clip_has_no_clip_and_a_wedge_is_a_polygon_clip():
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    wedge = SWedge((20.0, 20.0), 0.0, 90.0)
    clipped = pf.SPlacing(clip=(0.0, 0.0, 10.0, 10.0))
    builder.quads(clipped, [SItem("a.png", (0, 0, 8, 8), (0, 0, 8, 8), is_unclipped=True)])
    builder.quads(clipped, [SItem("a.png", (0, 0, 8, 8), (0, 0, 40, 40), wedge=wedge)])
    free, pie = builder.frame().items
    assert free.clips == [] and len(pie.clips) == 2 and pie.clips[1].pie is not None


def test_a_wedge_runs_clockwise_from_the_top_and_reaches_past_the_corners():
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    wedge = SWedge((20.0, 20.0), 0.0, 90.0)
    builder.quads(pf.SPlacing(), [SItem("a.png", (0, 0, 8, 8), (0, 0, 40, 40), wedge=wedge)])
    builder.quads(pf.SPlacing(), [SItem("a.png", (0, 0, 8, 8), (0, 0, 40, 40), wedge=wedge)], at=(10.0, 5.0))
    (plain, moved) = (item.clips[0].pie for item in builder.frame().items)
    assert plain == (20.0, 20.0, pytest.approx(math.hypot(40.0, 40.0)), 90.0, -90.0)  # from the top, clockwise
    assert moved[:2] == (30.0, 25.0)  # a text box's origin moves it with its pictures


def test_a_texts_items_are_placed_in_its_box():
    tile = STile("a.png", 0, 0, 4, 4)
    hooks = pf.STextHooks(
        lambda name, rect: [SItem("a.png", (0, 0, 4, 4), rect)], lambda guid: tile if guid == "7" else None
    )
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    items = [
        SDrawItem("box", translate(1.0, 2.0), (4.0, 4.0), color=(0, 0, 255)),
        SDrawItem("image", translate(0.0, 0.0), (6.0, 6.0), picture=SPictureRef("g", "background")),
        SDrawItem("image", translate(8.0, 0.0), (4.0, 4.0), picture=SPictureRef("icon:7", "icon")),
        SDrawItem("image", translate(8.0, 8.0), (4.0, 4.0), picture=SPictureRef("icon:8", "icon")),
        SDrawItem("text", translate(2.0, 3.0), (10.0, 8.0), text="Hi"),
    ]
    builder.text(pf.SPlacing(), items, (10.0, 20.0), hooks)
    fill, back, icon, glyphs = builder.frame().items  # the unknown icon draws nothing
    assert (fill.kind, apply(fill.matrix, 0, 0), fill.color) == ("fill", (11.0, 22.0), (0, 0, 255))
    assert apply(back.matrix, 0, 0) == (10.0, 20.0) and apply(icon.matrix, 0, 0) == (18.0, 20.0)
    assert (glyphs.kind, apply(glyphs.matrix, 0, 0), glyphs.text) == ("text", (12.0, 23.0), "Hi")


def test_a_widgets_box_is_kept_for_picking_and_the_checks():
    from types import SimpleNamespace

    node = object()
    entry = SimpleNamespace(node=node, rect=(5.0, 6.0, 7.0, 8.0), matrix=(1.0, 0.0, 0.0, 1.0, 100.0, 0.0))
    builder = pf.CFrameBuilder((100.0, 100.0), geometry)
    builder.box(entry)
    assert builder.frame().boxes[id(node)].size == (7.0, 8.0)
    assert apply(builder.frame().boxes[id(node)].matrix, 0, 0) == (105.0, 6.0)
