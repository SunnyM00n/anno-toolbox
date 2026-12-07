"""The ``NumberToString`` component's text."""

from __future__ import annotations

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine.components import numbertostring as n


def _text(value, precision=0, should_ignore=False):
    stored = {n.PRECISION: precision, n.IGNORE_PRECISION: should_ignore}
    return n.return_string(view_of("3cfe5969", stored=stored, writes={n.ENTRY_FLOAT: value}))


def test_a_number_takes_the_precision_with_a_point_and_no_separator():
    assert _text(1234.5678, 2) == "1234.57"
    assert _text(2.5, 0) == "2"  # C rounds a half to the even digit


def test_a_whole_number_ignores_the_precision_when_told_to():
    assert _text(255.0, 2, should_ignore=True) == "255"
    assert _text(255.0, 2) == "255.00"
    assert _text(0.25, 1, should_ignore=True) == "0.2"


def test_nothing_without_a_number_or_past_the_largest_precision():
    assert n.return_string(view_of("3cfe5969")) is None
    assert _text("12", 1) is None
    assert _text(float("nan"), 1) is None
    assert _text(1.0, 65) is None
