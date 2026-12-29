"""Named sample sets without Qt: a set is taken from one file's values without the file's key and stands in under another
file's, made-up values stay out, and the sets survive a save."""

from __future__ import annotations

import pytest

from annotoolbox.uiengine.samplesets import CSampleSets
from annotoolbox.uiengine.viewmodels import CSamples


def _samples() -> CSamples:
    samples = CSamples()
    samples.set("a/00000001", 5)
    samples.set("a/00000002/00000003", "x")
    samples.set("b/00000001", 9)
    samples.placeholder("a/00000004", 1.5)  # made up by the preview
    return samples


def test_a_set_holds_the_values_under_one_file_without_its_key_and_leaves_made_up_ones_out():
    sets = CSampleSets()
    assert sets.capture("menu", _samples(), "a") == 2
    assert sets.m_sets["menu"] == {"00000001": 5, "00000002/00000003": "x"}


def test_a_set_stands_in_under_another_file_and_replaces_a_value_set_by_hand():
    sets = CSampleSets()
    sets.capture("menu", _samples(), "a")
    target = CSamples()
    target.set("c/00000001", 1)
    assert sets.apply("menu", target, "c") == 2
    assert target.m_values == {"c/00000001": 5, "c/00000002/00000003": "x"}


def test_a_set_without_a_name_is_refused_and_one_that_is_not_there_raises():
    sets = CSampleSets()
    with pytest.raises(ValueError):
        sets.capture(" ", _samples(), "a")
    with pytest.raises(KeyError):
        sets.apply("none", CSamples(), "a")


def test_the_sets_survive_a_save_and_a_broken_file_gives_none(tmp_path):
    sets = CSampleSets()
    sets.capture("menu", _samples(), "a")
    sets.save(tmp_path / "x" / "sets.json")
    assert CSampleSets.load(tmp_path / "x" / "sets.json").m_sets == sets.m_sets
    sets.remove("menu")
    assert sets.names() == []
    (tmp_path / "bad.json").write_text("[1]", encoding="utf-8")
    assert CSampleSets.load(tmp_path / "bad.json").m_sets == {} and CSampleSets.load(tmp_path / "no.json").m_sets == {}
