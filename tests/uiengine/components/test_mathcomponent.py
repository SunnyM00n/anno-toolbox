"""The ``Math`` component's outputs."""

from __future__ import annotations

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine.components import mathcomponent as m


def test_square_and_root_of_a_value():
    view = view_of("243b4a0e", writes={m.VALUE: 9.0})
    assert (m.square(view), m.square_root(view)) == (81.0, 3.0)


def test_the_root_of_a_value_below_zero_is_zero_and_the_square_the_plain_square():
    view = view_of("243b4a0e", stored={m.VALUE: -4.0})
    assert (m.square(view), m.square_root(view)) == (16.0, 0.0)


def test_no_value_computes_nothing():
    view = view_of("243b4a0e")
    assert m.square(view) is None and m.square_root(view) is None
