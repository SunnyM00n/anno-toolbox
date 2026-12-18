import pytest

from annotoolbox.guiold import curves2070


@pytest.mark.parametrize("curve", range(19))
def test_every_curve_starts_at_nothing_and_ends_done(curve):
    assert curves2070.ease(curve, 0.0) == 0.0
    assert curves2070.ease(curve, 1.0) == 1.0
    assert curves2070.ease(curve, -1.0) == 0.0 and curves2070.ease(curve, 2.0) == 1.0


def test_the_programs_numbers_name_their_curves():
    assert curves2070.ease(0, 0.25) == 0.25  # linear
    assert curves2070.ease(1, 0.5) == 0.25  # quadratic in
    assert curves2070.ease(2, 0.25) == 0.5  # square root
    assert curves2070.ease(3, 0.25) == pytest.approx(0.125)  # quadratic in-out
    assert curves2070.ease(6, 0.5) == pytest.approx(0.5)  # sine in-out
    assert curves2070.ease(16, 0.3) < 0  # back in goes the other way first
    assert curves2070.ease(17, 0.7) > 1  # back out overshoots
    assert curves2070.ease(14, 1 / 2.75) == pytest.approx(1.0)  # bounce out touches the end


def test_the_lua_names_are_numbers_of_the_curves_and_an_unknown_number_is_linear():
    assert curves2070.LUA_CURVES["Linear"] == 0 and curves2070.LUA_CURVES["EaseOutBack"] == 17
    assert all(0 <= number < len(curves2070.CURVE_NAMES) for number in curves2070.LUA_CURVES.values())
    assert curves2070.ease(99, 0.4) == 0.4
