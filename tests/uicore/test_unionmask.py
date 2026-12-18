"""A mask run that adds up cuts where no piece covers, in the drawing and in the GPU batches."""

import numpy as np
import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QTransform

from annotoolbox.uicore import gpubatch, maskcut, uvmap
from annotoolbox.uicore.drawlist import EMaskMode, SClip, SDrawItem
from annotoolbox.uicore.picturedecode import SPicture
from annotoolbox.uiedit import canvas
from annotoolbox.uiengine import effects


def _run():
    pieces = (
        SClip((1, 0, 0, 1, 0, 0), (2, 4), mode=EMaskMode.UNION_OPENS),
        SClip((1, 0, 0, 1, 6, 0), (2, 4), mode=EMaskMode.UNION_CLOSES),
    )
    return SClip((1, 0, 0, 1, 0, 0), (8, 4), pieces=pieces)


def test_between_the_pieces_nothing_passes():
    item = SDrawItem("image", (1, 0, 0, 1, 0, 0), (8, 4), clips=[_run()])
    _, ((clip, pictures),) = maskcut.masked(item, None, 1.0)
    cover = canvas._layer_mask(clip, pictures, QTransform(), (8, 4), effects.soft_step)
    assert np.array_equal(cover[0], [1, 1, 0, 0, 0, 0, 1, 1])


def test_a_mirrored_mask_picture_is_sampled_mirrored():
    """The hairlines' fade and the tier portraits' arcs are masks with a negative ``UVScale``."""
    rgba = np.zeros((1, 4, 4), np.uint8)
    rgba[0, :2, 3] = 255
    soft = maskcut.HARD_CUT
    mirrored = uvmap.uv_map((0.0, 0.0), (-1.0, 1.0), 0.0, True, (4.0, 1.0))  # mirrored round the centre, clamped
    clip = SClip((1, 0, 0, 1, 0, 0), (4, 1), soft=soft, uv=mirrored)
    cover = canvas._layer_mask(clip, SPicture("half", rgba), QTransform(), (4, 1), effects.soft_step)
    assert np.array_equal(cover[0], [0, 0, 1, 1])
    assert gpubatch.clip_record(clip, effects).uv == mirrored


def test_the_pieces_are_one_group_of_gpu_records():
    batcher = gpubatch.CBatcher(effects)
    item = SDrawItem("image", (1, 0, 0, 1, 0, 0), (8, 4), clips=[_run()])
    item, masks = maskcut.masked(item, None, 1.0)
    batcher.layered(item, masks, lambda target: target.quad(item, None))
    assert [record.union for record in batcher.m_batches[0].clips] == [1, 1]
