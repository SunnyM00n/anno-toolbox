"""The scope of an asset's lock (mod/lockscope): the writers give ours Participant, ``scan`` finds what is account-wide."""

import xml.etree.ElementTree as ET

import pytest

from annotoolbox.mod import asset117, lockscope

OURS = 520_000_100


def _is_ours(guid: int) -> bool:
    return 520_000_000 <= guid <= 520_999_999


def _asset(template: str, guid: int = OURS, locked: str = "", base: int | None = None) -> str:
    head = f"<BaseAssetGUID>{base}</BaseAssetGUID>" if base else ""
    return (
        f"<Asset><Template>{template}</Template>{head}<Values><Standard><GUID>{guid}</GUID><Name>x</Name></Standard>"
        f"{locked}</Values></Asset>"
    )


def test_build_gives_an_account_template_the_participant_scope():
    for template in (
        "Portrait",
        "Skin",
        "Participant 3rdParty",
        "Participant Narrative Character (Can Not Own Objects)",
    ):
        asset = ET.fromstring(asset117.build(template, {"Standard/GUID": "1", "Locked/DefaultLockedState": "1"}))
        assert asset.findtext("Values/Locked/Scope") == "Participant", template
        assert asset.findtext("Values/Locked/DefaultLockedState") == "1"


def test_build_replaces_an_account_scope_that_a_vanilla_base_carried():
    for scope in ("Account", "CrossPlatform"):
        asset = ET.fromstring(asset117.build("Portrait", {"Standard/GUID": "1", "Locked/Scope": scope}))
        assert asset.findtext("Values/Locked/Scope") == "Participant"
    kept = ET.fromstring(asset117.build("Portrait", {"Standard/GUID": "1", "Locked/Scope": "MetaGame"}))
    assert kept.findtext("Values/Locked/Scope") == "MetaGame"  # not an account scope: left as it is


def test_build_gives_a_template_whose_default_is_not_account_no_scope():
    asset = ET.fromstring(asset117.build("Tree", {"Standard/GUID": "1", "Locked/DefaultLockedState": "0"}))
    assert asset.find("Values/Locked/Scope") is None
    assert ET.fromstring(asset117.build("Tree", {"Standard/GUID": "1"})).find("Values/Locked") is None


def test_build_with_the_whole_locked_block_removed_still_sets_the_scope():
    asset = ET.fromstring(asset117.build("Skin", {"Standard/GUID": "1", "Locked": None}))
    assert asset.findtext("Values/Locked/Scope") == "Participant"


def test_clone_asset_turns_the_copied_account_scope_into_participant():
    donor = _asset("Participant 3rdParty", 100, "<Locked><Scope>Account</Scope></Locked>")
    assert (
        ET.fromstring(asset117.clone_asset(donor, {"Standard/GUID": "5"})).findtext("Values/Locked/Scope")
        == "Participant"
    )
    by_default = _asset("Portrait", 100)
    assert ET.fromstring(asset117.clone_asset(by_default, {})).findtext("Values/Locked/Scope") == "Participant"
    own = asset117.clone_asset(donor, {"Locked/Scope": "MetaGame"})
    assert ET.fromstring(own).findtext("Values/Locked/Scope") == "MetaGame"  # the caller's own choice stands
    plain = _asset("Tree", 100)
    assert ET.fromstring(asset117.clone_asset(plain, {})).find("Values/Locked") is None


def test_scan_finds_the_scope_set_the_template_default_and_a_base():
    text = (
        "<ModOps><ModOp>"
        + _asset("Foo", OURS, "<Locked><Scope>Account</Scope></Locked>")
        + _asset("Portrait", OURS + 1)
        + _asset("Foo", OURS + 2, base=77)
        + _asset("Foo", OURS + 3, "<Locked><Scope>CrossPlatform</Scope></Locked>")
        + "</ModOp></ModOps>"
    )
    found = lockscope.scan(text, _is_ours, {77: "Title"})
    assert [(asset.guid, asset.scope) for asset in found] == [
        (OURS, "Account"),
        (OURS + 1, "Account"),
        (OURS + 2, "Account"),
        (OURS + 3, "CrossPlatform"),
    ]
    assert "template Portrait" in found[1].reason and "base asset 77" in found[2].reason
    assert lockscope.scan(text, _is_ours) != found  # without the game's templates a base is not followed


def test_scan_passes_what_is_participant_or_not_ours_or_not_account():
    text = (
        "<ModOps>"
        + _asset("Portrait", OURS, "<Locked><Scope>Participant</Scope></Locked>")
        + _asset("Portrait", 4000)  # a vanilla GUID: not ours to fix
        + _asset("Portrait", OURS + 1, "<Locked><Scope>MetaGame</Scope></Locked>")
        + _asset("Tree", OURS + 2)
        + _asset("Foo", OURS + 3, base=77)
        + "</ModOps>"
    )
    assert lockscope.scan(text, _is_ours, {77: "Tree"}) == []


def test_scan_sees_an_asset_nested_in_another_and_the_outer_one_too():
    inner = _asset("Skin", OURS + 1)
    outer = (
        f"<Asset><Template>Quest</Template><Values><Standard><GUID>{OURS}</GUID></Standard>"
        f"<Items>{inner}</Items><Locked><Scope>Account</Scope></Locked></Values></Asset>"
    )
    found = lockscope.scan(f"<ModOps>{outer}</ModOps>", _is_ours)
    assert sorted(asset.guid for asset in found) == [OURS, OURS + 1]


def test_scan_does_not_parse_a_text_without_a_guid_of_ours():
    assert lockscope.scan(b"<not xml " + b"<GUID>1234</GUID>", _is_ours) == []
    assert lockscope.scan(b"", _is_ours) == [] and lockscope.scan("<A/>", _is_ours) == []


def test_scan_raises_its_own_error_for_text_that_is_not_xml():
    with pytest.raises(lockscope.CLockScopeError):
        lockscope.scan(b"<ModOps><Asset><GUID>520000100</GUID>", _is_ours)


def test_the_participant_scope_rule():
    assert lockscope.participant_scope("Portrait", None) == "Participant"
    assert lockscope.participant_scope("Foo", "Account") == "Participant"
    assert lockscope.participant_scope("Foo", None) is None
    assert lockscope.participant_scope("Portrait", "Participant") is None
