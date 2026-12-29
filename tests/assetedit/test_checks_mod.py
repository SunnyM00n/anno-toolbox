"""The asset editor's checks of the mod as a whole (``assetedit.checks``): a GUID two assets of the mod define, a new
asset based on a game asset."""

from __future__ import annotations

import pytest
from tests.sources.sourcesfakes import asset_game

from annotoolbox.assetedit import checks
from annotoolbox.gamedata.assets.assetgame import open_game
from annotoolbox.gamedata.assets.changeset import SCarried
from annotoolbox.infra.i18n import tr


@pytest.fixture
def doc(tmp_path):
    return open_game("anno117", asset_game(tmp_path / "117"), tmp_path / "cache").document()


def _asset_file(path, *guids):
    body = "".join(f"<Asset><Values><Standard><GUID>{guid}</GUID></Standard></Values></Asset>" for guid in guids)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<ModOps><ModOp Type='add'>{body}</ModOp></ModOps>", encoding="utf-8")


def test_a_guid_two_assets_of_the_mod_define_is_an_error_naming_both(doc, tmp_path):
    guid = doc.new_asset("Good", "Iron")
    imported = tmp_path / "imported"
    _asset_file(imported / "data" / "assets.xml", guid, 9000001)
    doc.m_changes.m_carry.append(SCarried(str(imported)))
    found = checks.duplicates(doc)
    assert [(f.guid, f.severity) for f in found] == [(guid, checks.ERROR)]
    assert "data/assets.xml" in found[0].message and tr("assets.the_change_set") in found[0].message
    assert any(f.guid == guid for f in checks.final_check(doc))


def test_a_guid_twice_in_the_carried_files_is_found_and_a_skipped_file_does_not_count(doc, tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    _asset_file(first / "one.xml", 9000002)
    _asset_file(second / "two.xml", 9000002, 9000003)
    _asset_file(second / "skipped.xml", 9000003)
    doc.m_changes.m_carry += [SCarried(str(first)), SCarried(str(second), ["skipped.xml"])]
    assert [f.guid for f in checks.duplicates(doc)] == [9000002]


def test_a_new_asset_based_on_a_game_asset_is_warned_about_in_the_final_check_only(doc):
    own = doc.new_asset("House", "Villa")
    from_own = doc.new_asset("", "Big Villa", base=own)
    from_game = doc.new_asset("", "Big Hut", base=2001)
    found = [f for f in checks.final_check(doc) if f.path == "BaseAssetGUID"]
    assert [(f.guid, f.severity) for f in found] == [(from_game, checks.WARNING)]
    assert "2001" in found[0].message and from_own not in [f.guid for f in found]
    assert not [f for f in checks.check(doc) if f.path == "BaseAssetGUID"]


def test_an_imported_asset_names_its_game_base_in_its_own_xml(doc):
    guid = doc.new_asset("Good", "Iron")
    record = doc.m_changes.m_new[guid]
    record.xml = (
        f"<Asset><Template>Good</Template><BaseAssetGUID>1001</BaseAssetGUID><Values><Standard><GUID>{guid}</GUID>"
        "<Name>Iron</Name></Standard></Values></Asset>"
    )
    assert [f.guid for f in checks.game_bases(doc)] == [guid]


def _xml_asset(doc, template, values):
    guid = doc.new_asset("House", "Made")
    doc.m_changes.m_new[guid].xml = (
        f"<Asset><Template>{template}</Template><Values><Standard><GUID>{guid}</GUID><Name>Made</Name></Standard>"
        f"{values}</Values></Asset>"
    )
    return guid


def _character(doc, female=""):
    return _xml_asset(doc, "ThirdPersonCharacter", f"<ThirdPersonCharacter>{female}</ThirdPersonCharacter>")


def _listed(doc, guid):
    """The findings about the character list (the synthetic schema does not know the feature's own blocks)."""
    return [f for f in checks.check_asset(doc, guid) if f.path.endswith("DefaultCharacters")]


def _feature(doc, tag, *entries):
    items = "".join(f"<Item><DefaultCharacter>{entry}</DefaultCharacter></Item>" for entry in entries)
    config = f"<ThirdPersonConfig><DefaultCharacters>{items}</DefaultCharacters></ThirdPersonConfig>"
    return _xml_asset(doc, "FirstPersonFeature", f"<{tag}>{config}</{tag}>")


@pytest.mark.parametrize("tag", ["FirstPersonFeature", "ResidentCamFeature"])
def test_the_feature_block_is_found_by_its_content_under_either_name(doc, tag):
    twin = _character(doc)
    peasant = _character(doc, f"<FemaleVariation>{twin}</FemaleVariation>")
    assert _listed(doc, _feature(doc, tag, peasant)) == []
    empty = _feature(doc, tag)
    assert [(f.path, f.severity) for f in _listed(doc, empty)] == [
        (f"{tag}/ThirdPersonConfig/DefaultCharacters", checks.WARNING)
    ]


def test_the_character_list_names_characters_once_and_their_variation_is_another_one(doc):
    twin = _character(doc)
    peasant = _character(doc, f"<FemaleVariation>{twin}</FemaleVariation>")
    selfish = _character(doc, "<FemaleVariation>0</FemaleVariation>")
    doc.m_changes.m_new[selfish].xml = doc.m_changes.m_new[selfish].xml.replace("0</Female", f"{selfish}</Female")
    lost = _character(doc, "<FemaleVariation>2001</FemaleVariation>")  # a House, no character
    feature = _feature(doc, "ResidentCamFeature", peasant, peasant, 2001, 424242, "abc", selfish, lost)
    messages = [f.message for f in _listed(doc, feature)]
    assert tr("assets.character_listed_twice", ref=peasant) in messages
    assert tr("assets.asset_no_value_needs", ref=2001, needs="ThirdPersonCharacter") in messages
    assert tr("assets.no_asset_text", text=424242) in messages and tr("assets.text_no_guid", text="abc") in messages
    for ref, female in ((selfish, selfish), (lost, 2001)):
        assert tr("assets.female_variation_no_other_character", ref=ref, female=female) in messages
    assert len(messages) == 6


def test_an_asset_without_a_character_list_has_nothing_to_check(doc):
    plain = _xml_asset(doc, "House", "<Building><Upkeep>1</Upkeep></Building>")
    assert not [f for f in checks.check_asset(doc, plain) if "DefaultCharacters" in f.path]


def test_distinct_guids_and_unreadable_files_are_no_duplicates(doc, tmp_path):
    doc.new_asset("Good", "Iron")
    imported = tmp_path / "imported"
    _asset_file(imported / "a.xml", 9000004)
    (imported / "broken.xml").write_text("<ModOps><Asset>", encoding="utf-8")
    doc.m_changes.m_carry.append(SCarried(str(imported)))
    assert checks.duplicates(doc) == []
