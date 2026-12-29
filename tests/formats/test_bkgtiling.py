"""The state a background shows and the one tiling rule (bkgtiling.py)."""

from __future__ import annotations

from annotoolbox.formats import bkgtiling


def test_a_state_is_found_whatever_its_case_and_the_rest_is_the_first_of_the_rest_names():
    looks = {"Normal+MouseOver": 1, "EmptyLayout": 2, "Normal": 3}
    assert bkgtiling.named(looks, "normal+mouseover") == 1 and bkgtiling.named(looks, "Gone") is None
    assert bkgtiling.rest_state(looks) == 3
    assert bkgtiling.rest_state({"Other": 7, "More": 8}) == 7  # none of the names: the first
    assert bkgtiling.rest_state({}) is None


def test_one_tiling_rule_shares_what_is_left_among_the_flexible_parts_whole_or_not():
    share_out = bkgtiling.share_out
    assert share_out([2.0, 0.0, 2.0], [False, True, False], 20.0) == [2.0, 16.0, 2.0]
    assert share_out([2, 0, 0, 2], [False, True, True, False], 11, is_whole=True) == [2, 4, 3, 2]  # the first takes it
    assert share_out([5.0, 5.0], [False, False], 99.0) == [5.0, 5.0]
    assert share_out([4.0, 0.0], [False, True], 1.0) == [4.0, 0.0]  # nothing left: never negative
