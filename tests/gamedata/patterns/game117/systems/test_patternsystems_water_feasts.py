import pytest

from annotoolbox.gamedata.patterns.game117 import patternsystem117
from annotoolbox.gamedata.patterns.game117.systems import aqueducts, festivals, romanization

OWN = {
    "festivals": {"Festival", "FestivalDecision", "Parade", "FestivalFeature"},
    "aqueducts": {"AqueductFeature", "AqueductProducerSlot", "AqueductDistributor", "AqueductConnector"},
    "irrigation": {"IrrigationFeature", "IrrigationConsumer", "IrrigationPropagationSource"},
}


def _systems():
    return {s.name: s for module in (festivals, romanization, aqueducts) for s in module.SYSTEMS}


def test_the_modules_name_four_systems_each_once_and_discover_finds_them():
    names = set(_systems())
    assert names == {"festivals", "romanization", "aqueducts", "irrigation"}
    assert names <= {s.name for s in patternsystem117.discover()}
    assert {s.area for s in _systems().values()} == {"festivals", "romanization", "aqueducts"}


@pytest.mark.parametrize("name", sorted(OWN))
def test_the_stored_file_holds_the_systems_own_assets(name):
    stored = patternsystem117.read(name)
    assert stored is not None
    assert {row["template"] for row in stored["features"]} >= OWN[name]
    assert stored["lua"] and stored["facts"]


def test_romanization_has_no_assets_of_its_own_but_a_scene_and_a_block_on_buildings():
    stored = patternsystem117.read("romanization")
    assert stored["features"] == []
    assert [row["template"] for row in stored["ui_features"]] == ["RomanizationChoiceScene"]
    tags = {row["tag"]: row for row in stored["participants"]}
    assert tags["Romanization"]["assets"] > 50 and "ResidenceBuilding" in tags["Romanization"]["templates"]
    assert set(tags["RomanizationType"]["values"]) == {"Roman", "Regional"}


def test_the_aqueduct_consumer_is_optional_or_mandatory_and_irrigation_has_a_field_block():
    consumer = {row["tag"]: row for row in patternsystem117.read("aqueducts")["participants"]}
    assert set(consumer["AqueductConsumptionType"]["values"]) == {"Optional", "Mandatory"}
    irrigation = {row["tag"]: row for row in patternsystem117.read("irrigation")["participants"]}
    assert "ModulePolygonField" in irrigation["ModuleIrrigation"]["templates"]


def test_the_festival_lists_of_beliefs_link_festivals():
    tags = {row["tag"]: row for row in patternsystem117.read("festivals")["participants"]}
    assert tags["Festivals"]["links"]["Item/Festival"] == {"asset:Festival": 108}
    assert "FestivalFeature" in tags["DeityFestivals"]["templates"]
