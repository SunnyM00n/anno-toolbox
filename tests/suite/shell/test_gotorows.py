"""The rows of a "Go to…" list (``suite.shell.gotorows``): every word typed must be in the text, in any case."""

from __future__ import annotations

from annotoolbox.suite.shell import gotorows


def test_a_row_must_hold_every_word_in_any_case_and_keep_the_apps_order():
    items = [("Alpha Hut", 1), ("beta hut", 2), ("Beta Mill", 3)]
    assert gotorows.by_words(items, "HUT") == [("Alpha Hut", 1), ("beta hut", 2)]
    assert gotorows.by_words(items, "beta  hut") == [("beta hut", 2)]  # blanks between the words do not matter
    assert gotorows.by_words(items, "none") == []


def test_no_words_list_everything_up_to_the_limit():
    items = [(f"row {i}", i) for i in range(10)]
    assert gotorows.by_words(items, "") == items
    assert gotorows.by_words(items, "  ", limit=3) == items[:3]
    assert gotorows.by_words([], "x") == []
