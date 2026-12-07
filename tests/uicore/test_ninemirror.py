"""A negative UVScale mirrors a nine-slice picture as it mirrors a plain one."""

import numpy as np
from tests.uicore.uicorefakes import FakeEffects

from annotoolbox.uicore import gpubatch, uvmap
from annotoolbox.uicore.drawlist import SDrawItem
from annotoolbox.uicore.picturedecode import SPicture


def _columns(scale_x: float):
    batcher = gpubatch.CBatcher(FakeEffects())
    item = SDrawItem("image", (1, 0, 0, 1, 0, 0), (40, 20), nine=(0.25, 0.25, 0.25, 0.25),
                     uv=uvmap.uv_map((0.0, 0.0), (scale_x, 1.0), 0.0, True, (4.0, 4.0)))  # fmt: skip
    batcher.quad(item, SPicture("frame", np.zeros((4, 4, 4), np.uint8)))
    vertices = batcher.m_batches[0].vertices
    return float(vertices[vertices[:, 0] == 0, 2].max()), float(vertices[vertices[:, 0] == 40, 2].min())


def test_the_left_edge_takes_the_pictures_right_edge_when_mirrored():
    assert _columns(1.0) == (0.0, 1.0)
    assert _columns(-1.0) == (1.0, 0.0)
