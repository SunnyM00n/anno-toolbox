"""uimodel.edit: where Tab goes among siblings and how a position is moved, with no window."""

from __future__ import annotations

from annotoolbox.uimodel import edit


def test_tab_goes_round_the_ends_and_starts_at_the_ends_with_no_place():
    assert edit.step_index(3, 2, 1) == 0 and edit.step_index(3, 0, -1) == 2 and edit.step_index(3, 1, 1) == 2
    assert edit.step_index(3, None, 1) == 0 and edit.step_index(3, None, -1) == 2
    assert edit.step_index(0, None, 1) is None and edit.step_index(0, 0, 1) is None


def test_a_position_moves_in_x_and_y_only():
    assert edit.shifted((1.0, 2.0, 3.0), 10, -2) == (11.0, 0.0, 3.0)
    assert edit.shifted([0, 0, 5], edit.PASTE_OFFSET, edit.PASTE_OFFSET) == (10.0, 10.0, 5)
