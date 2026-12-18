"""``uimodel/curves``: the one easing library, and both older ease functions equal to it sample for sample."""

from __future__ import annotations

import pytest
from tests.uimodel.curvesamples import OLD2070, PHOENIX, STEPS

from annotoolbox.guiold import curves2070
from annotoolbox.uiengine import animations
from annotoolbox.uimodel import curves

POINTS = [i / STEPS for i in range(STEPS + 1)]


def test_every_widget_library_ease_is_a_library_curve_and_the_library_adds_the_root():
    assert tuple(animations.EASES) + (curves.ROOT_OUT, curves.HOLD) == curves.NAMES
    assert list(PHOENIX) == list(animations.EASES)


@pytest.mark.parametrize("name", list(PHOENIX))
def test_the_library_gives_the_widget_librarys_old_samples_exactly(name):
    got = [curves.ease(name, t) for t in POINTS]
    if name.startswith("Sine"):  # sin and cos are the platform's: their last digit differs between systems
        assert got == pytest.approx(PHOENIX[name], abs=1e-15, rel=0)
    else:
        assert got == PHOENIX[name]


@pytest.mark.parametrize("number", range(len(OLD2070)))
def test_the_2070_curves_equal_their_old_samples_to_float_rounding(number):
    """The shared in, out and in-out are written one way, so a curve differs from the old one's last digits only."""
    got = [curves2070.ease(number, t) for t in POINTS]
    assert got == pytest.approx(OLD2070[number], abs=1e-15, rel=0)
    assert got[0] == 0.0 and got[-1] == 1.0


def test_every_2070_curve_names_a_library_curve():
    assert len(curves2070.CURVE_NAMES) == len(OLD2070) == 19
    assert all(name in curves.NAMES for name in curves2070.CURVE_NAMES)


def test_a_curve_known_to_both_games_is_the_same_curve_in_both():
    assert [curves2070.ease(1, t) for t in POINTS] == [curves.ease("Quad_In", t) for t in POINTS]
    assert [curves2070.ease(2, t) for t in POINTS] == [curves.ease(curves.ROOT_OUT, t) for t in POINTS]


def test_a_held_curve_stays_at_the_start_until_the_end():
    assert [curves.ease(curves.HOLD, t) for t in (0.0, 0.5, 0.99)] == [0.0, 0.0, 0.0]
    assert curves.ease(curves.HOLD, 1.0) == 1.0


def test_an_unknown_name_is_linear_and_the_time_is_cut_to_the_range():
    assert curves.ease("Wobble_In", 0.3) == 0.3
    assert (curves.ease("Quad_In", -1.0), curves.ease("Quad_In", 2.0)) == (0.0, 1.0)


def test_handles_on_the_diagonal_are_linear_and_handles_bend_the_curve():
    assert curves.ease_bezier(curves.SBezier(), 0.37) == pytest.approx(0.37, abs=1e-12)
    slow_start = curves.SBezier((0.9, 0.0), (1.0, 1.0))
    assert curves.ease_bezier(slow_start, 0.0) == 0.0 and curves.ease_bezier(slow_start, 1.0) == pytest.approx(1.0)
    assert curves.ease_bezier(slow_start, 0.25) < 0.1
    shares = [curves.ease_bezier(slow_start, t) for t in POINTS]
    assert shares == sorted(shares)


def test_handles_with_x_out_of_range_are_cut_so_time_only_grows():
    wild = curves.SBezier((-5.0, 0.2), (7.0, 0.8))
    shares = [curves.ease_bezier(wild, t) for t in POINTS]
    assert shares == sorted(shares)
