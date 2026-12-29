"""The bands of a GUID range and the allocator that numbers a new key inside one (mod/guidrange.py)."""

from __future__ import annotations

import json

import pytest

from annotoolbox.mod.guidrange import (
    LOOKUP,
    RECORD,
    CRangeAllocator,
    SBand,
    SBandTable,
    span_of,
    split_bands,
)


def table(first: int = 1000, last: int = 1299, names=("a", "b", "c")) -> SBandTable:
    return SBandTable(first, last, split_bands(first, last, names))


def test_a_range_is_cut_into_equal_bands_and_the_last_takes_the_rest():
    assert split_bands(1000, 1099, ("a", "b", "c")) == (
        SBand("a", 1000, 1032),
        SBand("b", 1033, 1065),
        SBand("c", 1066, 1099),
    )


def test_with_slots_and_a_rest_band_every_band_has_the_width_of_a_slot_and_the_rest_takes_what_remains():
    assert split_bands(1000, 1099, ("a", "b"), slots=10, rest="x") == (
        SBand("a", 1000, 1009),
        SBand("b", 1010, 1019),
        SBand("x", 1020, 1099),
    )
    assert split_bands(1000, 1099, ("a", "b"), slots=10)[-1] == SBand("b", 1010, 1019)  # no rest band: the gap stays


@pytest.mark.parametrize(
    ("names", "first", "last"),
    [((), 1, 10), (("a", "a"), 1, 10), (("a", "b", "c"), 1, 2)],
)
def test_a_range_that_cannot_be_cut_is_an_error(names, first, last):
    with pytest.raises(ValueError, match="band|small"):
        split_bands(first, last, names)


def test_more_names_than_slots_or_a_rest_that_repeats_a_name_is_an_error():
    with pytest.raises(ValueError, match="no more names than slots"):
        split_bands(1, 100, ("a", "b", "c"), slots=2)
    with pytest.raises(ValueError, match="each once"):
        split_bands(1, 100, ("a", "b"), slots=4, rest="a")


def test_a_table_finds_the_band_of_a_guid_and_a_band_by_name():
    bands = table()
    assert bands.band_of(1000).name == "a" and bands.band_of(1299).name == "c" and bands.band_of(999) is None
    assert bands.holds(1150) and not bands.holds(1300)
    assert bands.band("b").first == 1100
    with pytest.raises(ValueError, match="no band 'z'"):
        bands.band("z")


def test_span_of_reads_a_pair_and_a_band_table():
    assert span_of((5, 9)) == (5, 9) and span_of(table()) == (1000, 1299)


def test_a_new_key_is_numbered_in_its_band_and_the_next_one_follows_it():
    alloc = CRangeAllocator(1000, 1299, bands=table())
    assert alloc.get("x", band="b") == 1100 and alloc.get("y", band="b") == 1101
    assert alloc.get("z", band="a") == 1000
    assert alloc.get("x", band="c") == 1100  # a known key keeps its number, whatever band is asked


def test_a_key_without_a_band_is_numbered_above_everything_handed_out_as_before():
    alloc = CRangeAllocator(1000, 1299, bands=table())
    alloc.get("x", band="b")
    assert alloc.get("plain") == 1101


def test_a_full_band_sends_the_key_above_everything_and_no_number_is_given_twice():
    alloc = CRangeAllocator(1000, 1299, bands=table(1000, 1005, ("a", "b")))
    numbers = [alloc.get(f"k{i}", band="a") for i in range(5)]
    assert numbers[:3] == [1000, 1001, 1002] and numbers[3:] == [1003, 1004]  # b's numbers: a's are full
    assert len(set(numbers)) == 5
    assert alloc.get("late", band="b") == 1005  # b still has what a spilled around


def test_a_band_skips_numbers_an_earlier_unbanded_run_took():
    alloc = CRangeAllocator(1000, 1299, existing={"old": 1100, "older": 1101}, bands=table())
    assert alloc.get("new", band="b") == 1102


def test_a_band_asked_of_an_allocator_without_bands_or_a_name_it_lacks_is_an_error():
    with pytest.raises(ValueError, match="without bands"):
        CRangeAllocator(1000, 1299).get("x", band="a")
    with pytest.raises(ValueError, match="no band 'z'"):
        CRangeAllocator(1000, 1299, bands=table()).get("x", band="z")


def test_bands_outside_the_range_are_an_error():
    with pytest.raises(ValueError, match="outside the GUID range"):
        CRangeAllocator(1000, 1100, bands=table())


def test_the_bands_are_not_written_and_the_numbers_keep_their_file(tmp_path):
    registry = tmp_path / "r.json"
    alloc = CRangeAllocator(1000, 1299, registry=registry, bands=table())
    alloc.get("x", band="c")
    alloc.save()
    data = json.loads(registry.read_text(encoding="utf-8"))
    assert set(data) == {"format", "range", "guids", "names"} and data["guids"] == {"x": 1200}
    again = CRangeAllocator(1000, 1299, registry=registry)  # a Toolbox without bands reads it all the same
    assert again.get("x") == 1200 and again.get("y") == 1201


def test_a_recording_pass_numbers_in_key_order_each_in_its_band(tmp_path):
    alloc = CRangeAllocator(1000, 1299, registry=tmp_path / "r.json", mode=RECORD, bands=table())
    for key, band in (("zeta", "a"), ("alpha", "b"), ("mid", "a")):
        alloc.get(key, band=band)
    assert alloc.commit_plan() == {"alpha": 1100, "mid": 1000, "zeta": 1001}


def test_a_lookup_refuses_a_key_the_file_lacks_even_with_a_band():
    alloc = CRangeAllocator(1000, 1299, mode=LOOKUP, bands=table())
    with pytest.raises(KeyError):
        alloc.get("x", band="a")
