"""The deep zoom of the preview (``uiedit.regiondraw``): the part picked, its size within the caps, a part drawn
alone matching the same place of the whole picture, and the preview widget asking for and keeping parts."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from annotoolbox.uiedit import phoenixdraw, preview, previewdraw, regiondraw
from annotoolbox.uiedit.canvas import pixel_array
from annotoolbox.uiengine.layout import SDrawItem, SFrame


def _app() -> None:
    QApplication.instance() or QApplication([])


def test_a_zoom_past_the_largest_picture_is_capped_and_the_part_stays_within_the_caps():
    assert not regiondraw.is_capped((1920.0, 1080.0), 2.0) and regiondraw.is_capped((1920.0, 1080.0), 2.2)
    region, (width, height) = regiondraw.region_for((1920.0, 1080.0), (500.0, 300.0, 650.0, 400.0), 8.0)
    assert region[0] < 500.0 and region[2] > 650.0  # a margin round the view
    assert (width, height) == (round((region[2] - region[0]) * 8), round((region[3] - region[1]) * 8))
    assert max(width, height) <= previewdraw.MAX_SIDE_PX and width * height <= regiondraw.MAX_PIXELS
    _, huge = regiondraw.region_for((19200.0, 10800.0), (0.0, 0.0, 19200.0, 10800.0), 4.0)
    assert max(huge) <= previewdraw.MAX_SIDE_PX and huge[0] * huge[1] <= regiondraw.MAX_PIXELS * 1.01
    assert regiondraw.region_for((1920.0, 1080.0), (3000.0, 0.0, 3100.0, 50.0), 8.0) is None  # nothing in view


def test_a_part_drawn_alone_is_the_same_place_of_the_whole_picture():
    _app()
    frame, probe = previewdraw.probe_frame()
    zoom = 8.0
    whole = previewdraw.draw(
        previewdraw.SDrawRequest(frame, probe, (768, 512), phoenixdraw.DRAWING), previewdraw.EBackend.REFERENCE
    )[0]
    region = (24.0, 16.0, 72.0, 48.0)
    part = previewdraw.draw(
        previewdraw.SDrawRequest(regiondraw.region_frame(frame, region), probe, (384, 256), phoenixdraw.DRAWING),
        previewdraw.EBackend.REFERENCE,
    )[0]
    cut = whole.copy(int(region[0] * zoom), int(region[1] * zoom), 384, 256).convertToFormat(part.format())
    difference = np.abs(pixel_array(cut).astype(int) - pixel_array(part).astype(int))
    assert (difference <= 4).mean() > 0.995  # edges of the nine-slice may round differently by a pixel


def test_items_that_do_not_reach_the_part_are_left_out_and_the_others_moved():
    near = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 100.0, 100.0), (10.0, 10.0))
    far = SDrawItem("image", (1.0, 0.0, 0.0, 1.0, 900.0, 900.0), (10.0, 10.0))
    part = regiondraw.region_frame(SFrame((1920.0, 1080.0), [near, far]), (96.0, 96.0, 160.0, 160.0))
    assert part.size == (64.0, 64.0) and [item.matrix[4:] for item in part.items] == [(4.0, 4.0)]
    assert near.matrix[4:] == (100.0, 100.0)  # the frame itself is untouched


def test_the_preview_asks_for_a_sharp_part_past_the_cap_and_keeps_it_while_it_covers_the_view():
    _app()
    widget = preview.CPreview()
    widget.resize(400, 300)
    widget.m_is_fit = False
    frame = SFrame((1920.0, 1080.0))
    widget.m_frame = frame
    widget.m_zoom, widget.m_offset = 1.0, QPointF(0, 0)
    assert widget._picture_key(frame)[5] is None
    widget.m_zoom = 8.0
    first = widget._picture_key(frame)
    region, size = first[5], first[2]
    assert region is not None and size[0] <= previewdraw.MAX_SIDE_PX
    widget._m_drawn = (first, None)
    widget.m_offset = QPointF(-8, -8)  # a short pan inside the margin: the same part
    assert widget._picture_key(frame)[5] == region
    widget.m_offset = QPointF(-4000, -2000)
    assert widget._picture_key(frame)[5] != region
    widget.set_world(None)
