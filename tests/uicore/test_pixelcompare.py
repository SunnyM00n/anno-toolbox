"""The pixel comparison (uicore/pixelcompare) on synthetic pictures: an equal element passes, a moved edge or a
shifted colour fails, the world behind is not judged, and the difference picture frames each box."""

import numpy as np
import pytest

from annotoolbox.uicore import pixelcompare
from annotoolbox.uicore.pixelcompare import SCompareBox


def _picture(left: int, grey: int = 200) -> np.ndarray:
    out = np.full((40, 60, 3), 30, np.uint8)
    out[10:30, left : left + 20] = grey
    return out


BOX = SCompareBox("Panel", "scene", (5, 5, 45, 35))
COVER = np.ones((40, 60), np.float32)


def test_an_equal_element_passes():
    report = pixelcompare.compare(_picture(10), _picture(10), COVER, [BOX])
    assert report.passed and report.share == 1.0 and report.elements[0].edge_share == 1.0


def test_an_edge_within_two_pixels_passes_and_one_further_fails():
    near = pixelcompare.compare(_picture(10), _picture(12), COVER, [BOX])
    assert near.elements[0].edge_share == pytest.approx(1.0)
    far = pixelcompare.compare(_picture(10), _picture(16), COVER, [BOX])
    assert far.elements[0].edge_share < 0.9 and not far.passed


def test_a_mean_color_past_four_of_255_fails():
    report = pixelcompare.compare(_picture(10, 200), _picture(10, 230), COVER, [BOX])
    assert report.elements[0].color_delta > 4.0 and not report.passed


def test_pixels_the_ui_does_not_cover_fully_are_not_judged():
    cover = np.zeros((40, 60), np.float32)
    report = pixelcompare.compare(_picture(10), _picture(30), cover, [BOX])
    assert not report.elements[0].is_compared and not report.passed and report.share == 0.0
    with pytest.raises(ValueError, match="size"):
        pixelcompare.compare(_picture(10), np.zeros((10, 10, 3), np.uint8), COVER, [BOX])


def test_the_difference_picture_frames_each_box_and_the_report_names_the_failed():
    report = pixelcompare.compare(
        _picture(10), _picture(16), COVER, [BOX, SCompareBox("Gone", "scene", (70, 70, 80, 80))]
    )
    picture = pixelcompare.difference(_picture(10), _picture(16), report)
    assert tuple(picture[5, 20]) == pixelcompare.FAIL and picture.shape == (40, 60, 3)
    text = pixelcompare.report_text(report, "scene")
    assert text.startswith("scene at 60 x 40: FAIL, 0 of 1") and "scene/Panel" in text and "1 not compared" in text


def test_the_largest_value_grows_over_a_disc_round_each_pixel():
    assert pixelcompare.grow(np.array([[False, True, False]]), 1.0).tolist() == [[True, True, True]]
    assert pixelcompare.grow(np.array([[0.0, 1.0, 0.0]]), 0.0).tolist() == [[0.0, 1.0, 0.0]]
