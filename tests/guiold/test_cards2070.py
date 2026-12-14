import math

import pytest

from annotoolbox.guiold import cards2070

SIZE = (200.0, 100.0)


def test_type_0_and_unknown_types_switch_at_once():
    for kind in (0, 12, -1):
        assert not cards2070.lasts(kind)
        assert cards2070.card_looks(kind, 0.1, SIZE) == (cards2070.HIDDEN, cards2070.PLAIN)


def test_the_cross_fade_takes_the_old_out_as_the_new_comes_in():
    old, new = cards2070.card_looks(3, 0.5, SIZE)
    assert old.alpha == pytest.approx(0.5) and new.alpha == pytest.approx(0.5)
    assert cards2070.card_looks(3, 0.25, SIZE)[1].alpha == pytest.approx(0.125)  # quadratic in-out


@pytest.mark.parametrize("kind", [4, 5, 6, 7])
def test_types_4_to_7_show_both_until_the_end(kind):
    assert cards2070.card_looks(kind, 0.9, SIZE) == (cards2070.PLAIN, cards2070.PLAIN)
    assert cards2070.card_looks(kind, 1.0, SIZE) == (cards2070.HIDDEN, cards2070.PLAIN)


@pytest.mark.parametrize(("kind", "way"), [(8, (0, 1)), (9, (0, -1)), (10, (1, 0)), (11, (-1, 0))])
def test_a_slide_moves_both_cards_by_the_layouts_size(kind, way):
    old, new = cards2070.card_looks(kind, 0.999999, SIZE)
    assert old.offset == pytest.approx((way[0] * 200, way[1] * 100), abs=0.01)
    assert new.offset == pytest.approx((0, 0), abs=0.01)
    old, new = cards2070.card_looks(kind, 0.0, SIZE)
    assert old.offset == (0, 0) and new.offset == pytest.approx((-way[0] * 200, -way[1] * 100))
    assert abs(sum(cards2070.card_looks(kind, 0.7, SIZE)[0].offset)) > abs(sum((way[0] * 200, way[1] * 100)))  # back


def test_a_flip_tilts_the_card_that_faces_the_screen_and_only_effect_panels_flip():
    old, new = cards2070.card_looks(1, 0.25, SIZE)
    assert old.is_visible and not new.is_visible and 0 < old.tilt[1] < math.pi / 2 and old.tilt[0] == 0
    assert old.scale == (1.0, 1.0)
    old, new = cards2070.card_looks(2, 0.75, SIZE)
    assert new.is_visible and not old.is_visible and new.tilt[1] == 0 and -math.pi / 2 < new.tilt[0] < 0
    assert cards2070.card_looks(1, 0.25, SIZE, is_flipping=False) == (cards2070.HIDDEN, cards2070.PLAIN)


def test_a_flip_ends_with_the_new_card_facing_the_screen():
    _, new = cards2070.card_looks(1, 0.999999, SIZE)
    assert new.tilt == pytest.approx((0.0, 0.0), abs=1e-3)
