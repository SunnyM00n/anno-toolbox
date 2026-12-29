"""The release check against the last released build (suite/project/releasecheck.py)."""

from __future__ import annotations

import pytest

from annotoolbox.suite.project import releasecheck as release


def asset(guid: int, name: str, template: str = "Thing") -> str:
    return (
        f"<Asset><Template>{template}</Template>"
        f"<Values><Standard><GUID>{guid}</GUID><Name>{name}</Name></Standard></Values></Asset>"
    )


def build(folder, assets=(), patches=()):
    folder.mkdir(parents=True, exist_ok=True)
    ops = "".join(f'<ModOp Type="add" GUID="1" Path="/Values/Assets">{asset(*a)}</ModOp>' for a in assets)
    ops += "".join(f'<ModOp GUID="{guid}" Path="{path}" Type="replace"><X/></ModOp>' for guid, path in patches)
    (folder / "assets.xml").write_text(f"<ModOps>{ops}</ModOps>", encoding="utf-8", newline="\n")
    return folder


def codes(findings):
    return sorted(f.code for f in findings if f.code.startswith("R"))


def test_a_snapshot_holds_the_added_assets_and_the_patched_targets(tmp_path):
    folder = build(tmp_path / "b", [(100, "A"), (101, "B", "Other")], [(7, "/Values/X")])
    snap = release.snapshot(folder)
    assert snap.assets == {100: ("Thing", "A"), 101: ("Other", "B")}
    assert snap.targets == ["1|/Values/Assets", "7|/Values/X"]


def test_a_snapshot_round_trips_through_its_file_and_none_before_the_first_release(tmp_path):
    assert release.read_snapshot(tmp_path) is None
    snap = release.snapshot(build(tmp_path / "b", [(100, "A")], [(7, "/p")]))
    release.write_snapshot(tmp_path, snap)
    assert release.read_snapshot(tmp_path) == snap


@pytest.mark.parametrize("text", ["{", '{"format": 9, "assets": {}, "targets": []}', '{"format": 1}', "[]"])
def test_a_snapshot_file_that_is_not_one_is_a_release_error(tmp_path, text):
    (tmp_path / release.FILE).write_text(text, encoding="utf-8")
    with pytest.raises(release.CReleaseError):
        release.read_snapshot(tmp_path)


def test_new_assets_and_targets_are_free(tmp_path):
    old = release.snapshot(build(tmp_path / "a", [(100, "A")], [(7, "/p")]))
    new = release.snapshot(build(tmp_path / "b", [(100, "A"), (102, "C")], [(7, "/p"), (8, "/q")]))
    assert release.compare(old, new) == []


def test_a_removed_guid_is_an_error_and_names_where_the_asset_went(tmp_path):
    old = release.snapshot(build(tmp_path / "a", [(100, "A")]))
    new = release.snapshot(build(tmp_path / "b", [(200, "A")]))
    (finding,) = release.compare(old, new)
    assert finding.code == "R01" and finding.level == "error" and "GUID 200" in finding.message


def test_a_changed_template_name_or_a_dropped_target_is_an_error(tmp_path):
    old = release.snapshot(build(tmp_path / "a", [(100, "A"), (101, "B")], [(7, "/p")]))
    new = release.snapshot(build(tmp_path / "b", [(100, "A", "Other"), (101, "B2")]))
    assert codes(release.compare(old, new)) == ["R02", "R03", "R04"]


def test_the_check_without_a_release_notes_it_and_blocks_only_on_errors(tmp_path):
    folder = build(tmp_path / "mod", [(100, "A")])
    report = release.check(folder, tmp_path)
    assert report.is_ok and any("no release" in note for note in report.notes)


def test_the_check_with_a_release_fails_the_build_that_breaks_it_and_joins_the_lint(tmp_path):
    release.write_snapshot(tmp_path, release.snapshot(build(tmp_path / "old", [(100, "A")])))
    report = release.check(build(tmp_path / "mod", [(300, "A")]), tmp_path)
    assert not report.is_ok and "R01" in codes(report.findings)


def test_a_file_that_is_not_xml_is_left_to_the_lint(tmp_path):
    folder = build(tmp_path / "b", [(100, "A")])
    (folder / "broken.xml").write_text("<ModOps", encoding="utf-8", newline="\n")
    assert release.snapshot(folder).assets == {100: ("Thing", "A")}
