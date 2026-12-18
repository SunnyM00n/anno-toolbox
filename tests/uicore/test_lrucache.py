"""``uicore/lrucache``: a cache that gives up its least recently used entry, one at a time."""

import pytest

from annotoolbox.uicore.lrucache import CLru


def test_the_least_recently_used_entry_goes_first_and_reading_counts_as_use():
    cache = CLru(2)
    cache["a"], cache["b"] = 1, 2
    assert cache["a"] == 1  # a is the newest now
    cache["c"] = 3
    assert "b" not in cache and "a" in cache and "c" in cache and len(cache) == 2


def test_get_gives_the_default_for_none_and_clear_empties():
    cache = CLru(1)
    assert cache.get("x") is None and cache.get("x", 5) == 5
    cache["x"] = 1
    assert cache.get("x") == 1
    cache.clear()
    assert len(cache) == 0 and "x" not in cache


def test_a_cache_keeps_at_least_one_entry():
    with pytest.raises(ValueError, match="at least one"):
        CLru(0)
