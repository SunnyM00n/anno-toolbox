from annotoolbox.gamedata.patterns.game117 import patternsystem117
from annotoolbox.gamedata.patterns.game117.systems import military, seasons, workforce


def _templates(stored: dict, key: str = "features") -> dict[str, int]:
    return {row["template"]: row["assets"] for row in stored[key]}


def _tags(stored: dict) -> dict[str, int]:
    return {row["tag"]: row["assets"] for row in stored["participants"]}


def test_the_four_systems_are_discovered_once_and_in_their_areas():
    found = {system.name: system.area for system in patternsystem117.discover()}
    assert found["military"] == "military"
    assert found["seasons"] == "seasons"
    assert found["workforce"] == "workforce"
    assert found["city-status"] == "workforce"
    assert len(military.SYSTEMS) + len(seasons.SYSTEMS) + len(workforce.SYSTEMS) == 4


def test_the_volcano_stays_with_the_incidents():
    selected = {selector.template for system in seasons.SYSTEMS for selector in system.features}
    assert "VolcanoPhase" not in selected and "VolcanoEruptionManagerBalancing" not in selected
    incidents = patternsystem117.read("incidents")
    assert "VolcanoPhase" in _templates(incidents)


def test_the_military_holds_both_branches_and_the_combat_rules():
    stored = patternsystem117.read("military")
    templates = _templates(stored)
    assert templates["LandUnit"] == 12 and templates["NavalUnit"] == 15
    assert {
        "AttackType",
        "AttackModifier",
        "ShipConfiguration",
        "ShipModule",
        "RecruitmentBuilding",
        "UnitCamp",
    } <= set(templates)
    assert {"ObjectmenuUnitScene", "ObjectmenuRecruitmentScene"} <= set(_templates(stored, "ui_features"))
    tags = _tags(stored)
    assert tags["Recruitment"] and tags["ShipModuleOwner"] and tags["AttackBehavior"]
    assert any(name.endswith("COMRecruitmentData") for name in (row["class"] for row in stored["lua"]))


def test_the_seasons_have_their_assets_and_the_shared_ambient_shape():
    stored = patternsystem117.read("seasons")
    assert _templates(stored) == {"Season": 2, "SeasonPool": 1, "SeasonFeature": 1, "WeatherFeature": 1}
    ambients = next(row for row in stored["participants"] if row["tag"] == "Ambients")
    assert {"Season", "VolcanoPhase"} <= set(ambients["templates"])


def test_the_workforce_and_the_city_status_files():
    workforce_file = patternsystem117.read("workforce")
    assert _templates(workforce_file) == {"UIConfigWorkforce": 1}
    assert _tags(workforce_file)["ConnectedWorkforce"] == 14
    status = patternsystem117.read("city-status")
    assert _templates(status) == {"CityStatus": 105}
    assert _tags(status)["AttributeEffectsRoman"] and _tags(status)["ConditionCityStatus"]
