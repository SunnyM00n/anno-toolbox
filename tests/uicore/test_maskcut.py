"""Which masks cut by shape: a picture with clear parts does, a solid one stays a rectangle clip."""

import numpy as np

from annotoolbox.uicore import maskcut
from annotoolbox.uicore.drawlist import SClip, SDrawItem, SPictureRef
from annotoolbox.uicore.picturedecode import SPicture


class COnePicture:
    def __init__(self, alpha: np.ndarray) -> None:
        rgba = np.zeros((*alpha.shape, 4), np.uint8)
        rgba[..., 3] = alpha
        self.m_picture = SPicture("mask", rgba)

    def get(self, ref, size_px):
        return self.m_picture


def _item():
    return SDrawItem(
        "image", (1, 0, 0, 1, 0, 0), (4, 4), clips=[SClip((1, 0, 0, 1, 0, 0), (4, 4), SPictureRef("guid", "guid"))]
    )


def test_a_shaped_hard_mask_multiplies_the_alpha():
    alpha = np.full((4, 4), 255, np.uint8)
    alpha[:, :2] = 0
    item, masks = maskcut.masked(_item(), COnePicture(alpha), 1.0)
    assert len(masks) == 1 and item.clips[0].soft == maskcut.HARD_CUT


def test_a_solid_hard_mask_stays_a_rectangle_clip():
    item, masks = maskcut.masked(_item(), COnePicture(np.full((4, 4), 255, np.uint8)), 1.0)
    assert not masks and item.clips[0].soft is None
