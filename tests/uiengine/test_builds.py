"""The record of the game build each project UI file was saved against: noting, comparing, keeping and reading back."""

from __future__ import annotations

from annotoolbox.uiengine.builds import CBuilds


def test_a_file_saved_against_another_build_is_older_and_one_against_this_build_is_not():
    record = CBuilds()
    record.record("a", "100")
    record.record("b", "200")
    assert record.older("200") == ["a"]
    assert record.older("200", ["b"]) == []
    assert record.older("100", ["a", "b"]) == ["b"]


def test_an_unknown_build_is_not_noted_and_says_nothing():
    record = CBuilds()
    record.record("a", None)
    record.record("b", "")
    assert record.m_builds == {}
    record.record("c", "1")
    assert record.older(None) == [] and record.older("") == []


def test_a_later_save_replaces_the_build_and_the_record_survives_a_save(tmp_path):
    record = CBuilds()
    record.record("a", "1")
    record.record("a", "2")
    record.save(tmp_path / "sub" / "builds.json")
    assert CBuilds.load(tmp_path / "sub" / "builds.json").m_builds == {"a": "2"}
    assert not list((tmp_path / "sub").glob("*.tmp"))


def test_a_missing_or_broken_record_is_empty(tmp_path):
    assert CBuilds.load(tmp_path / "none.json").m_builds == {}
    for text in ("{", "[]", '{"builds": [1]}', '{"builds": 3}'):
        (tmp_path / "bad.json").write_text(text, encoding="utf-8")
        assert CBuilds.load(tmp_path / "bad.json").m_builds == {}
