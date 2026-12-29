"""scripts/static_analysis.py: reading MSVC and clang-tidy output, and what counts as a new warning against the baseline."""

from pathlib import Path

import pytest
from tests.fakes import load_script

sa = load_script("static_analysis")

MSVC = (
    "core\\a.c(12) : warning C6011: Dereferencing NULL pointer 'p'. : Lines: 10, 11, 12\n"
    "core\\a.c(12) : warning C6011: Dereferencing NULL pointer 'p'. : Lines: 10, 11, 12\n"
    "vendor\\x.c(3): warning C4100: unused\n"
    "core\\b.c(7,3): error C2065: 'q': undeclared identifier\n"
    "cl : Command line warning D9025\n"
)
TIDY = (
    "C:/lib/core/a.c:40:5: warning: Access to field 'kept' results in a dereference [clang-analyzer-core.NullDereference]\n"
    "C:/lib/core/a.c:41:5: note: Left side of '&&' is false\n"
)


def keep_core(path: Path) -> bool:
    return "core" in path.parts


def test_msvc_output_is_read_once_per_place_and_only_for_the_files_kept():
    found = sa.parse("msvc", MSVC, Path("/lib"), keep_core)
    assert [(Path(w.file).name, w.line, w.check, w.kind) for w in found] == [
        ("a.c", 12, "C6011", "warning"),
        ("b.c", 7, "C2065", "error"),
    ]


def test_tidy_output_gives_warnings_not_notes():
    found = sa.parse("tidy", TIDY, Path("/lib"), lambda path: True)
    assert [(w.line, w.check) for w in found] == [(40, "clang-analyzer-core.NullDereference")]


def test_a_moved_line_or_folder_or_a_changed_line_note_is_the_same_warning():
    one = sa.SWarning("msvc", "/lib/core/a.c", 12, "C6011", "NULL 'p'. : Lines: 10, 11, 12")
    moved = sa.SWarning("msvc", "/lib/world/a.c", 90, "C6011", "NULL 'p'. : Lines: 88, 89, 90")
    other = sa.SWarning("msvc", "/lib/core/a.c", 12, "C6011", "NULL 'q'. : Lines: 10")
    assert one.key == moved.key != other.key


def test_only_warnings_beyond_the_baseline_count_are_new():
    warn = [sa.SWarning("msvc", "/lib/a.c", n, "C6031", "ignored") for n in (1, 2, 3)]
    assert [w.line for w in sa.new_against(warn, sa.Counter({warn[0].key: 2}))] == [3]
    assert sa.new_against(warn, sa.Counter({warn[0].key: 3})) == []


KEY = ("tidy", "a.c", "bugprone-x", "m 'é'")
OTHER = ("msvc", "b.c", "C1", "n")


def test_the_baseline_survives_writing_and_reading(tmp_path):
    base = sa.SBaseline(
        {KEY: sa.SEntry(2, "fp", "why", "2026-12-23"), OTHER: sa.SEntry(1)},
        [{"tool": "msvc", "check": "C9", "contains": "x", "verdict": "harmless", "note": "n"}],
        "note",
        {"msvc": "1"},
    )
    path = tmp_path / "b.json"
    sa.write_baseline(path, base)
    assert sa.load_baseline(path) == base
    assert sa.load_baseline(tmp_path / "none.json") == sa.SBaseline()


def test_the_old_row_form_is_read_as_untriaged(tmp_path):
    path = tmp_path / "old.json"
    path.write_text('{"note": "", "tools": {}, "entries": [["tidy", "a.c", "c", "m", 3]]}', encoding="utf-8")
    base = sa.load_baseline(path)
    assert (
        base.entries[("tidy", "a.c", "c", "m")] == sa.SEntry(3)
        and base.verdict(("tidy", "a.c", "c", "m")) == "untriaged"
    )


def test_an_unknown_verdict_is_refused(tmp_path):
    path = tmp_path / "bad.json"
    row = '{"tool":"t","file":"f","check":"c","message":"m","count":1,"verdict":"maybe"}'
    path.write_text('{"entries": [' + row + "]}", encoding="utf-8")
    with pytest.raises(ValueError, match="maybe"):
        sa.load_baseline(path)


def test_a_class_covers_a_key_with_no_verdict_of_its_own_and_the_keys_own_wins():
    classes = [{"tool": "msvc", "check": "C6031", "contains": "lstrcpynA", "verdict": "harmless", "note": ""}]
    mine, other = ("msvc", "a.c", "C6031", "Return value ignored: 'lstrcpynA'."), ("msvc", "a.c", "C6031", "'fgets'")
    base = sa.SBaseline({mine: sa.SEntry(1), other: sa.SEntry(1)}, classes)
    assert (base.verdict(mine), base.verdict(other)) == ("harmless", "untriaged")
    base.entries[mine] = sa.SEntry(1, "defect")
    assert base.verdict(mine) == "defect"


def test_an_update_keeps_verdicts_marks_new_keys_untriaged_and_drops_gone_ones():
    gone = ("msvc", "gone.c", "C2", "x")
    base = sa.SBaseline({KEY: sa.SEntry(2, "fp", "why", "2026-12-01"), gone: sa.SEntry(1, "fp")})
    merged = base.merged(sa.Counter({KEY: 3, OTHER: 1}), "2026-12-23")
    assert merged.entries[KEY] == sa.SEntry(3, "fp", "why", "2026-12-01")
    assert merged.entries[OTHER] == sa.SEntry(1, "untriaged", "", "2026-12-23")
    assert gone not in merged.entries


def test_a_run_fails_for_a_new_warning_or_an_untriaged_known_one_not_for_a_judged_one():
    warn = sa.SWarning("tidy", "/lib/a.c", 1, "bugprone-x", "m 'é'")
    judged = sa.SBaseline({KEY: sa.SEntry(1, "fp")})
    assert not sa.fails([warn], judged, sa.new_against([warn], judged.counts()))
    open_one = sa.SBaseline({KEY: sa.SEntry(1)})
    assert sa.fails([warn], open_one, [])
    assert sa.fails([warn], sa.SBaseline(), [warn])
    assert "UNTRIAGED (read it, then give it a verdict): 1" in sa.summary([warn], open_one, [], Path("/lib"), True)
