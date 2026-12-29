import re

from annotoolbox.gamedata.patterns.game2070 import patternkind2070, patternsystem2070


def test_every_system_has_a_unique_kebab_name_a_summary_facts_and_known_kinds():
    systems = patternsystem2070.discover()
    names = [system.name for system in systems]
    assert len(names) == len(set(names)) and len(systems) >= 3
    kinds = {kind.name for kind in patternkind2070.discover()}
    for system in systems:
        assert re.fullmatch(r"[a-z]+(-[a-z]+)*", system.name), system.name
        assert system.area and system.summary and system.facts and system.tags and system.features
        assert set(system.kinds) <= kinds, system.name
        for selector in system.features:
            re.compile(selector.names)


def test_every_system_has_a_stored_file_and_every_stored_file_a_system():
    systems = {system.name: system for system in patternsystem2070.discover()}
    stored = {path.stem for path in patternsystem2070.SYSTEM_DIR.glob("*.json")}
    assert stored == set(systems)
    for name, system in systems.items():
        file = patternsystem2070.read(name)
        assert file is not None and file["game_build"] != "unknown" and file["facts"] == list(system.facts), name


def test_every_selector_and_every_tag_of_a_system_finds_something_in_the_install():
    for system in patternsystem2070.discover():
        file = patternsystem2070.read(system.name)
        assert file is not None
        assert all(row["assets"] > 0 for row in file["features"]), (system.name, "a selector found nothing")
        assert len(file["features"]) == len(system.features), system.name
        assert [row["tag"] for row in file["participants"] if not row["assets"]] == [], system.name


def test_the_energy_file_holds_the_balancing_section_the_plants_and_the_items():
    file = patternsystem2070.read("energy")
    assert file is not None
    templates = {row["template"] for row in file["features"]}
    assert {"DefaultValues", "DataSetItem", "FactoryBuilding", "IslandEnergyProductionUpgradeItem"} <= templates
    tags = {row["tag"]: row for row in file["participants"]}
    assert tags["CooldownLevel"]["paths"] == {"Balancing/Energy/CooldownLevel": 1}
    assert tags["ActiveEnergyProduction"]["templates"]["WarehouseWithGuns"] == 6
