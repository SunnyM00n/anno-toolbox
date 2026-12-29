from annotoolbox.gamedata.patterns.game117 import patternkind117, patternsystem117


def test_every_system_has_its_stored_file_and_names_things_that_exist():
    kinds = {kind.name for kind in patternkind117.discover()}
    for system in patternsystem117.discover():
        stored = patternsystem117.read(system.name)
        assert stored is not None and (stored["features"] or stored["ui_features"]), system.name
        assert system.summary and system.area and system.facts, system.name
        assert set(system.kinds) <= kinds, system.name


def test_the_two_worked_examples_find_their_assets_in_the_stored_files():
    incidents = patternsystem117.read("incidents")
    assert {row["template"] for row in incidents["features"]} >= {
        "FireIncident",
        "RiotIncident",
        "IllnessIncident",
        "TremoreIncident",
    }
    assert {row["tag"] for row in incidents["participants"] if row["assets"]} >= {
        "IncidentInfectable",
        "IncidentResolver",
    }
    faith = patternsystem117.read("faith")
    assert {row["template"] for row in faith["features"]} >= {"ReligionBalancing", "Patron"}
    assert {row["template"] for row in faith["ui_features"]} == {"ReligionScene", "ObjectMenuReligionScene"}
    assert any(row["tag"] == "Belief" and row["assets"] for row in faith["participants"])
