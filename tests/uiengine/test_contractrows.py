"""The Contract dock's rows without Qt: a summary per kind, a missing write is a refusal and a missing read only unused,
each line lands under its section."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import contractrows as rows


def _coverage(missing=(), fatal=(), kinds=()):
    return SimpleNamespace(
        kinds=[SimpleNamespace(name=name, total=total, covered=covered) for name, total, covered in kinds],
        missing=list(missing),
        fatal=list(fatal),
    )


def test_a_missing_write_is_a_refusal_and_a_missing_read_is_only_unused():
    found = rows.rows_of(
        _coverage(
            missing=["read a.b"],
            fatal=["write a.c", "list d", "item write d[e]"],
            kinds=[("reads", 2, 1), ("writes", 3, 2), ("lists", 1, 0), ("item writes", 1, 0), ("item reads", 1, 1)],
        )
    )
    levels = {(row.section, row.is_summary): row.level for row in found}
    assert levels[("read", True)] == rows.UNUSED and levels[("write", True)] == rows.REFUSAL
    assert levels[("item read", True)] == rows.HELD
    lines = {row.text: (row.section, row.level) for row in found if not row.is_summary}
    assert lines == {
        "read a.b": ("read", rows.UNUSED),
        "write a.c": ("write", rows.REFUSAL),
        "list d": ("list", rows.REFUSAL),
        "item write d[e]": ("item write", rows.REFUSAL),
    }


def test_a_missing_write_of_a_field_the_engine_waits_for_is_listed_again_in_its_own_group():
    found = rows.rows_of(
        _coverage(
            fatal=["write a.GlobalPopupPosition", "write a.Other", "item write list[Item.GlobalPosition]",
                   "item write list[Item.DropSuccessful]", "list GlobalPosition", "write a.GlobalPositionX"],
            kinds=[("writes", 3, 0)],
        )
    )  # fmt: skip
    waits = [row for row in found if row.section == rows.WAITS]
    assert (waits[0].is_summary, waits[0].total, waits[0].level) == (True, 3, rows.REFUSAL)
    assert [row.text for row in waits[1:]] == ["write a.GlobalPopupPosition", "item write list[Item.GlobalPosition]",
                                              "item write list[Item.DropSuccessful]"]  # fmt: skip
    assert sum(row.text == "write a.GlobalPopupPosition" for row in found) == 2  # and under "write", as before
    assert not any(row.section == rows.WAITS for row in rows.rows_of(_coverage(fatal=["write a.c"])))
    assert not rows.is_held(found)


def test_a_scene_that_carries_everything_is_held_and_one_that_does_not_is_not():
    held = rows.rows_of(_coverage(kinds=[("reads", 2, 2), ("writes", 1, 1)]))
    assert rows.is_held(held)
    assert not rows.is_held(rows.rows_of(_coverage(fatal=["write x"], kinds=[("writes", 1, 0)])))


def test_a_kind_the_dock_does_not_know_is_left_out_and_a_line_starts_under_its_longest_section():
    found = rows.rows_of(_coverage(kinds=[("mystery", 1, 0), ("item reads", 1, 0)], missing=["item read q[r]"]))
    assert [(row.section, row.is_summary) for row in found] == [("item read", True), ("item read", False)]
    assert rows.section_of("item write x") == "item write" and rows.section_of("nonsense") == "write"
