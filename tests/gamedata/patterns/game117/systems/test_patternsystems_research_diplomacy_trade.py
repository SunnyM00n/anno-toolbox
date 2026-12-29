import pytest

from annotoolbox.gamedata.patterns.game117 import patternsystem117
from annotoolbox.gamedata.patterns.game117.systems import diplomacy, research, trade

MODULES = {"research": research, "diplomacy": diplomacy, "trade": trade}


def _templates(file, key="features"):
    return {row["template"]: row["assets"] for row in file[key]}


def _tags(file):
    return {row["tag"]: row for row in file["participants"]}


@pytest.mark.parametrize("area", sorted(MODULES))
def test_a_module_names_one_system_of_its_own_area(area):
    (system,) = MODULES[area].SYSTEMS
    assert system.area == area and system.facts and system.tags and system.lua
    assert len(set(system.tags)) == len(system.tags)  # a tag named twice would be counted twice
    assert {row.template for row in system.features}.isdisjoint(row.template for row in system.ui_features)


@pytest.mark.parametrize("area", sorted(MODULES))
def test_the_stored_file_is_the_systems_and_holds_its_lua_classes(area):
    (system,) = MODULES[area].SYSTEMS
    file = patternsystem117.read(system.name)
    assert file is not None and file["system"] == system.name
    assert file["lua"]


def test_research_holds_the_tree_the_unlocks_and_the_ways_to_ask_for_them():
    file = patternsystem117.read("research-and-techs")
    assert _templates(file)["Tech"] == 249 and _templates(file)["TechCategory"] == 6
    assert _templates(file)["FeatureUnlock"] and _templates(file)["UnlockableAsset"]
    assert "StateChecker" not in _templates(file)  # a quest component, not research
    assert _templates(file, "ui_features").keys() == {"TechTreeScene", "NeedsUnlockNotificationScene"}
    tags = _tags(file)
    assert tags["TechHandler"]["templates"].keys() >= {"Participant Human", "Participant 2ndParty (Rival)"}
    assert tags["ConditionUnlocked"]["assets"] > tags["ConditionTechResearched"]["assets"] > 0
    assert tags["TechState"]["values"] == {"NeighborResearched": 43}
    assert any(row["class"].endswith("CTechTreeSceneObject") for row in file["lua"])


def test_diplomacy_holds_the_actions_the_reasons_and_the_participants_block():
    file = patternsystem117.read("diplomacy")
    templates = _templates(file)
    assert templates["DiplomacyBalancing"] == 1 and templates["DiplomacyReason"] > 1000
    assert {name for name in templates if name.endswith("Action")} >= {"DiplomacyTreatyAction", "DiplomacyWarAction"}
    reason = next(row for row in file["features"] if row["template"] == "DiplomacyReason")
    assert "DiplomacyReason/ReasonType/Template" in reason["enums"]
    assert _templates(file, "ui_features").keys() == {"DiplomacyScene", "WarDeclarationScene", "ReputationScene"}
    assert _tags(file)["Diplomacy"]["templates"].keys() >= {"Participant Human", "Participant 2ndParty (Rival)"}
    assert any(row["class"].endswith("CDiplomacyManager") for row in file["lua"])


def test_trade_holds_the_features_the_traders_and_the_ships_part():
    file = patternsystem117.read("trade-routes")
    assert set(_templates(file)) >= {"TradeRouteFeature", "PassiveTradeFeature", "TradeBuilding"}
    assert _templates(file, "ui_features").keys() >= {"TradeRouteScene", "ObjectMenuTradePier"}
    tags = _tags(file)
    assert tags["TradeRouteVehicle"]["templates"] == {"NavalUnit": 15}
    assert tags["TradeShipUpgrade"]["templates"] == {"ShipBuff": 118}
    assert tags["Trader"]["templates"].get("Participant 3rdParty") == 7
    assert any(row["class"].endswith("CTradeRouteManager") for row in file["lua"])
