"""The dependency lint (``mod.modlintdeps``): missing requirements, load order circles, incompatible pairs, nested
mods the loader skips and the notes, over synthetic mod folders."""

import json
from pathlib import Path

from annotoolbox.mod import modlintdeps
from annotoolbox.modloader.mods import read_mod
from annotoolbox.modloader.resolve import SResolution, resolve


def mod(folders: Path, mod_id: str, *, version: str = "1", **dependencies) -> Path:
    folder = folders / mod_id
    folder.mkdir(parents=True)
    info = {"ModID": mod_id, "Anno": 8, "Version": version, "Dependencies": dependencies}
    (folder / "modinfo.json").write_text(json.dumps(info), encoding="utf-8", newline="\n")
    return folder


def codes(findings) -> list[str]:
    return sorted(finding.code for finding in findings)


def lint(folder: Path, folders=None, profile=None):
    return modlintdeps.lint_dependencies(folder, folders, profile)


def test_a_folder_that_is_no_mod_of_the_game_has_nothing_to_say(tmp_path):
    assert lint(tmp_path) == ([], [])
    (tmp_path / "modinfo.json").write_text("not json", encoding="utf-8")
    assert lint(tmp_path) == ([], [])
    (tmp_path / "modinfo.json").write_text('{"ModID": "x", "Anno": 7}', encoding="utf-8")
    assert lint(tmp_path) == ([], [])


def test_a_required_mod_that_is_nowhere_is_found_and_without_the_mods_folder_noted(tmp_path):
    folder = mod(tmp_path / "mods", "a", Require=["gone"])
    findings, notes = lint(folder, [tmp_path / "mods"])
    assert codes(findings) == ["M01"] and "not found" in findings[0].message and notes == []
    findings, notes = lint(folder)
    assert findings == [] and "give the mods folder" in notes[0]


def test_an_installed_requirement_is_pulled_in_as_an_import_does(tmp_path):
    folders = tmp_path / "mods"
    folder = mod(folders, "a", Require=["b"])
    mod(folders, "b")
    assert lint(folder, [folders]) == ([], [])


def test_a_profile_says_which_requirement_is_installed_but_not_on(tmp_path):
    folders = tmp_path / "mods"
    folder = mod(folders, "a", Require=["b"])
    mod(folders, "b")
    profile = tmp_path / "profile.txt"
    profile.write_text("a\n# b\n", encoding="utf-8")
    findings, notes = lint(folder, [folders], profile)
    assert codes(findings) == ["M01"] and "installed but not on" in findings[0].message and notes == []
    profile.write_text("# a\nb\n", encoding="utf-8")
    findings, notes = lint(folder, [folders], profile)
    assert findings == [] and "does not switch a on" in notes[0]


def test_an_incompatible_pair_is_found_when_both_are_on(tmp_path):
    folders = tmp_path / "mods"
    folder = mod(folders, "a", Incompatible=["b"])
    mod(folders, "b")
    profile = tmp_path / "p.txt"
    profile.write_text("a\nb\n", encoding="utf-8")
    assert codes(lint(folder, [folders], profile)[0]) == ["M03"]


def test_a_load_order_circle_and_a_load_after_on_a_late_mod_are_found(tmp_path):
    folders = tmp_path / "mods"
    folder = mod(folders, "a", LoadAfter=["b"])
    mod(folders, "b", LoadAfter=["a"])
    mod(folders, "late", LoadAfter=["*"])
    profile = tmp_path / "p.txt"
    profile.write_text("a\nb\nlate\n", encoding="utf-8")
    assert "M02" in codes(lint(folder, [folders], profile)[0])
    late = mod(folders, "c", LoadAfter=["late"])
    profile.write_text("c\nlate\n", encoding="utf-8")
    assert codes(lint(late, [folders], profile)[0]) == ["M05"]


def test_a_modinfo_below_a_parked_folder_is_no_nested_mod(tmp_path):
    folder = mod(tmp_path, "a")
    mod(folder / "-old", "b")
    mod(folder / "fine", "c")
    found = modlintdeps.hidden_nested(folder)
    assert [(f.code, f.where, f.is_unverified) for f in found] == [("M04", "-old/b", True)]
    assert codes(lint(folder)[0]) == ["M04"]


def test_only_the_asked_mods_concern_and_the_notes_come_on_request(tmp_path):
    folders = tmp_path / "mods"
    first = mod(folders, "a", Require=["gone"], Optional=["spare"], Deprecate=["old"])
    second = mod(folders, "old")
    resolution = resolve([read_mod(first, 8)[0], read_mod(second, 8)[0]])
    assert modlintdeps.resolution_findings(resolution, {"someone else"}) == []
    assert codes(modlintdeps.resolution_findings(resolution)) == ["M01"]
    noted = modlintdeps.resolution_findings(resolution, has_notes=True)
    assert codes(noted) == ["M01", "M06", "M08"]
    assert {f.level for f in noted if f.code != "M01"} == {"info"}


def test_two_copies_and_the_resolutions_own_notes_are_notes():
    resolution = SResolution(duplicates=[("a", "2", "old folder")], notes=["something"])
    assert modlintdeps.resolution_findings(resolution) == []
    assert codes(modlintdeps.resolution_findings(resolution, has_notes=True)) == ["M07", "M09"]
