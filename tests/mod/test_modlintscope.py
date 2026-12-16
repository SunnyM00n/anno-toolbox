"""Rule S01 (mod/modlintscope.py): no asset a mod adds is locked account-wide."""

import json
from pathlib import Path

import pytest

from annotoolbox.mod import modlint, modlintscope
from annotoolbox.suite import features

BRANCH_GUID = 520_000_100  # in the range the fixture registers
MOD_GUID = 2_070_000_100
OTHER_GUID = 1_500_000_100  # in no registered range: only an adding operation counts it
ACCOUNT = "<Locked><Scope>Account</Scope></Locked>"


@pytest.fixture(autouse=True)
def ranges():
    features.extensions(features.GUID_RANGES)  # the source checkout's own first
    features.register(features.GUID_RANGES, "probe a", (520_000_000, 520_999_999))
    features.register(features.GUID_RANGES, "probe b", (2_070_000_000, 2_070_999_999))
    yield
    features._g_points[features.GUID_RANGES].pop("probe a")
    features._g_points[features.GUID_RANGES].pop("probe b")


def _mod(tmp_path: Path, files: dict[str, str]) -> Path:
    mod = tmp_path / "my-mod"
    mod.mkdir()
    (mod / "modinfo.json").write_text(
        json.dumps({"Anno": 8, "ModID": "my-mod", "Version": "1.0.0", "Difficulty": "unchanged"}), encoding="utf-8"
    )
    for name, text in files.items():
        (mod / name).parent.mkdir(parents=True, exist_ok=True)
        (mod / name).write_text(text, encoding="utf-8")
    return mod


def _asset(template: str, guid: int, locked: str = "") -> str:
    return (
        f"<Asset><Template>{template}</Template><Values>"
        f"<Standard><GUID>{guid}</GUID><Name>x</Name></Standard>{locked}</Values></Asset>"
    )


def _ops(template: str, guid: int, locked: str = "", attributes: str = 'Type="addNextSibling" GUID="93600"') -> str:
    return f"<ModOps><ModOp {attributes}>{_asset(template, guid, locked)}</ModOp></ModOps>"


def _codes(mod: Path) -> list[str]:
    return [finding.code for finding in modlint.lint_mod(mod).findings]


def test_lint_mod_runs_the_rule_for_every_caller(tmp_path):
    mod = _mod(tmp_path, {"data/config/export/assets.xml": _ops("Skin", BRANCH_GUID)})
    (finding,) = [found for found in modlint.lint_mod(mod).findings if found.code == "S01"]
    assert finding.where == "data/config/export/assets.xml" and str(BRANCH_GUID) in finding.message
    assert "Skin" in finding.message and "Participant" in finding.message


def test_an_asset_a_mod_adds_is_a_finding_whatever_its_guid(tmp_path):
    mod = _mod(tmp_path, {"a.xml": _ops("Skin", OTHER_GUID), "b.xml": _ops("Foo", OTHER_GUID, ACCOUNT)})
    assert {finding.where for finding in modlintscope.lint_scope(mod, lambda guid: False)} == {"a.xml", "b.xml"}
    assert "S01" in _codes(mod)


def test_the_loaders_other_ways_to_add_count_too(tmp_path):
    shorthand = _ops("Skin", OTHER_GUID, attributes='Add="/AssetList/Assets"')
    appended = _ops("Skin", OTHER_GUID, attributes='Path="/AssetList/Assets" Append="x"')
    bare = f"<ModOps>{_asset('Skin', OTHER_GUID)}</ModOps>"
    upper = _ops("Skin", OTHER_GUID, attributes='Type="ADDPREVSIBLING" GUID="1"')
    mod = _mod(tmp_path, {"a.xml": shorthand, "b.xml": appended, "c.xml": bare, "d.xml": upper})
    assert {finding.where for finding in modlintscope.lint_scope(mod)} == {"a.xml", "b.xml", "c.xml", "d.xml"}


def test_a_replaced_or_skipped_or_merged_asset_adds_nothing(tmp_path):
    mod = _mod(
        tmp_path,
        {
            "a.xml": _ops("Skin", OTHER_GUID, attributes='Type="replace" GUID="93600"'),
            "b.xml": _ops("Skin", OTHER_GUID, attributes='Type="addNextSibling" GUID="1" Skip="1"'),
            "c.xml": _ops("Skin", OTHER_GUID, attributes='Type="merge" GUID="1"'),
        },
    )
    assert modlintscope.lint_scope(mod, lambda guid: False) == []


def test_a_range_counts_its_assets_in_any_operation(tmp_path):
    replace = 'Type="replace" GUID="93600"'
    mod = _mod(tmp_path, {"a.xml": _ops("Skin", BRANCH_GUID, attributes=replace)})
    assert modlintscope.lint_scope(mod, lambda guid: False) == []
    assert [finding.where for finding in modlintscope.lint_scope(mod)] == ["a.xml"]  # the registered range


def test_an_asset_found_twice_is_named_once(tmp_path):
    mod = _mod(tmp_path, {"a.xml": _ops("Skin", BRANCH_GUID)})
    (finding,) = modlintscope.lint_scope(mod)
    assert "1 asset(s)" in finding.message


def test_an_asset_of_either_block_with_an_account_scope_is_a_finding(tmp_path):
    cross_platform = "<Locked><Scope>CrossPlatform</Scope></Locked>"
    mod = _mod(
        tmp_path, {"a.xml": _ops("Foo", MOD_GUID, ACCOUNT), "sub/b.xml": _ops("Foo", BRANCH_GUID, cross_platform)}
    )
    assert {finding.where for finding in modlintscope.lint_scope(mod)} == {"a.xml", "sub/b.xml"}


def test_participant_scope_and_other_templates_pass(tmp_path):
    mod = _mod(
        tmp_path,
        {
            "a.xml": _ops("Skin", BRANCH_GUID, "<Locked><Scope>Participant</Scope></Locked>"),
            "c.xml": _ops("Tree", BRANCH_GUID),
        },
    )
    assert modlintscope.lint_scope(mod) == [] and "S01" not in _codes(mod)


def test_a_file_that_is_no_xml_is_left_to_the_lints_own_rule(tmp_path):
    mod = _mod(tmp_path, {"a.xml": f"<ModOps><Asset><GUID>{BRANCH_GUID}</GUID>"})
    assert modlintscope.lint_scope(mod) == []
    assert "X01" in _codes(mod)


def test_many_assets_in_one_file_make_one_finding_that_names_the_first_few(tmp_path):
    text = "<ModOps>" + "".join(_ops("Portrait", BRANCH_GUID + i)[8:-9] for i in range(5)) + "</ModOps>"
    (finding,) = modlintscope.lint_scope(_mod(tmp_path, {"a.xml": text}))
    assert "5 asset(s)" in finding.message and "and 2 more" in finding.message
