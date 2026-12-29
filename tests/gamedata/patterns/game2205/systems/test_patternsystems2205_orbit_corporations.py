"""The orbit, event, corporation and interface systems of 2205's sheet (docs/asset-patterns-2205.md): their definitions, a
synthetic install for the tags that carry the idea, and the stored files."""

import re

import pytest
from tests.mod.sheet2205fakes import TEMPLATES, sheet_tree

from annotoolbox.gamedata.patterns.game2205 import pattern2205, patternkind2205, patternsystem2205
from annotoolbox.gamedata.patterns.game2205.systems import corporations, events, interface, orbit

MODULES = (orbit, events, corporations, interface)
NAMES = {
    "orbit",
    "central-tech-unit",
    "event-sessions",
    "other-corporations",
    "difficulty",
    "notifications-feedback-tips",
    "achievements-store",
}
EXTRA_TEMPLATES = TEMPLATES.replace(
    "</Templates>",
    "<Group><Name>c</Name>"
    "<Template><Name>OrbitLaboratory</Name><Properties><Standard /><Factory /><OrbitModule /></Properties></Template>"
    "<Template><Name>WeightedDecision</Name><Properties><Standard /><WeightedDecision /></Properties></Template>"
    "</Group></Templates>",
)
ORBIT_ASSETS = (
    "<Group><Assets>"
    "<Asset><Template>OrbitLaboratory</Template><Values><Standard><GUID>40</GUID><Name>orbit laboratory 01</Name></Standard>"
    "<Factory><Input><Item><Type>AstronautsEarth</Type><Amount>40960</Amount></Item></Input>"
    "<Output><Item><Type>Knowledge</Type><Amount>40960</Amount></Item></Output></Factory>"
    "<OrbitModule><EmittedHeat>81920</EmittedHeat></OrbitModule></Values></Asset>"
    "<Asset><Template>WeightedDecision</Template><Values><Standard><GUID>41</GUID><Name>-> Alive</Name></Standard>"
    "<WeightedDecision><ExecuteAction>DoSmallBid</ExecuteAction><Decisions><Item><Decision>"
    "<Template>DecisionRatioCheck</Template><Values><DecisionValue1><AA_DecisionValueType>CreditValue"
    "</AA_DecisionValueType></DecisionValue1></Values></Decision></Item></Decisions></WeightedDecision></Values></Asset>"
    "</Assets></Group>"
)


def synthetic_sheet(with_assets: bool = True):
    files = {"data/config/game/asset/templates.xml": EXTRA_TEMPLATES}
    if with_assets:
        files["data/config/game/asset/orbit.xml"] = ORBIT_ASSETS
    return pattern2205.load(sheet_tree(**files), "1.8 data18")


def systems():
    return [system for module in MODULES for system in module.SYSTEMS]


def participant(file, tag):
    return next(row for row in file["participants"] if row["tag"] == tag)


def test_the_four_modules_define_the_seven_systems_once_with_a_summary_and_facts():
    found = [system.name for system in systems()]
    assert sorted(found) == sorted(NAMES) and len(found) == len(set(found))
    for system in systems():
        assert system.summary and system.facts and system.features and system.tags, system.name


def test_every_name_pattern_compiles_and_no_tag_or_selector_repeats_inside_a_system():
    for system in systems():
        for selector in system.features + system.ui_features:
            re.compile(selector.names)
        assert len(set(system.tags)) == len(system.tags), system.name
        selectors = [(s.template, s.names) for s in system.features + system.ui_features]
        assert len(set(selectors)) == len(selectors), system.name


def test_the_kinds_a_system_names_are_kinds_of_the_sheet():
    kinds = {kind.name for kind in patternkind2205.discover()}
    for system in systems():
        assert set(system.kinds) <= kinds, (system.name, set(system.kinds) - kinds)


def test_the_discovery_finds_them_next_to_the_energy_systems():
    assert NAMES <= {system.name for system in patternsystem2205.discover()}


def test_a_laboratory_is_found_by_its_blocks_and_by_the_goods_it_names():
    system = next(s for s in orbit.SYSTEMS if s.name == "orbit")
    sheet = synthetic_sheet()
    file = patternsystem2205.build(system, patternsystem2205.collect(sheet, [system])["orbit"], sheet.game_build)
    assert [(row["template"], row["assets"]) for row in file["features"]] == [("OrbitLaboratory", 1)]
    knowledge = participant(file, "=Knowledge")
    assert knowledge["templates"] == {"OrbitLaboratory": 1} and knowledge["paths"] == {"Factory/Output/*/Type": 1}
    assert participant(file, "=AstronautsEarth")["paths"] == {"Factory/Input/*/Type": 1}
    assert participant(file, "EmittedHeat")["templates"] == {"OrbitLaboratory": 1}
    assert participant(file, "=AstronautsMoon")["assets"] == 0  # a good the install does not use


def test_a_decision_is_found_by_its_check_and_value_type_and_the_action_it_runs():
    system = next(s for s in corporations.SYSTEMS if s.name == "other-corporations")
    sheet = synthetic_sheet()
    file = patternsystem2205.build(system, patternsystem2205.collect(sheet, [system])["other-corporations"], "x")
    assert file["features"][0]["template"] == "WeightedDecision"
    assert participant(file, "=DecisionRatioCheck")["templates"] == {"WeightedDecision": 1}
    assert participant(file, "=CreditValue")["assets"] == 1
    assert participant(file, "ExecuteAction")["values"] == {"DoSmallBid": 1}
    assert participant(file, "=ShareCount")["assets"] == 0


def test_an_install_without_the_orbit_has_no_assets_and_the_check_reports_the_gone_group(tmp_path):
    system = next(s for s in orbit.SYSTEMS if s.name == "orbit")
    patternsystem2205.update(synthetic_sheet(), [system], tmp_path)
    assert patternsystem2205.check(synthetic_sheet(), [system], tmp_path) == []
    lines = patternsystem2205.check(synthetic_sheet(with_assets=False), [system], tmp_path)
    assert lines[0] == "system orbit:" and "  gone group: OrbitLaboratory" in lines
    assert any(line.startswith("  gone tag: =Knowledge") for line in lines)


def test_a_system_of_the_group_without_a_file_is_reported_for_the_update_to_write(tmp_path):
    system = next(s for s in events.SYSTEMS if s.name == "event-sessions")
    assert patternsystem2205.check(synthetic_sheet(), [system], tmp_path) == [
        "system event-sessions: no file (run update)"
    ]


@pytest.fixture(scope="module")
def stored():
    return {name: patternsystem2205.read(name) for name in NAMES}


def test_every_stored_file_exists_with_the_installs_build_and_its_facts(stored):
    for name, file in stored.items():
        assert file is not None, name
        assert file["game_build"].endswith("data18") and file["facts"] and file["participants"], name
        assert all(row["assets"] for row in file["participants"]), name  # every tag is found in the install


def counts(file, group="features"):
    return {(row["template"], row["names"]): row["assets"] for row in file[group]}


def test_the_stored_orbit_systems_hold_the_stations_buildings_and_the_units_reactors(stored):
    orbit_file = counts(stored["orbit"])
    assert orbit_file[("OrbitLaboratory", "")] == 5 and orbit_file[("OrbitModule", "")] == 7
    assert participant(stored["orbit"], "=Knowledge")["templates"]["OrbitLaboratory"] == 5
    assert participant(stored["orbit"], "ActiveResearchKnowledgeCosts")["templates"] == {"ScienceResearch": 55}
    unit = counts(stored["central-tech-unit"])
    assert unit == {
        ("CentralTechUnit", ""): 4,
        ("CentralTechUnitReactor", ""): 6,
        ("CentralTechUnitReactorActive", ""): 6,
    }


def test_the_stored_event_corporation_and_difficulty_systems_count_their_assets(stored):
    sessions = counts(stored["event-sessions"])
    assert sessions[("SessionEvent", "")] == 20 and sessions[("EventSector", "")] == 2
    assert sessions[("EventQuestOptional", "")] == 360
    corporation = counts(stored["other-corporations"])
    assert corporation[("WeightedDecision", "")] == 45 and corporation[("DecisionNode", "")] == 13
    assert corporation[("CorporationProfile", "")] == 7
    assert participant(stored["other-corporations"], "ExecuteAction")["assets"] == 22
    difficulty = counts(stored["difficulty"])
    assert difficulty[("DifficultyBalancing", "")] == 1 and difficulty[("DifficultyUpgradePermission", "")] == 4
    assert participant(stored["difficulty"], "=ConditionCorporationDifficulty")["templates"]["Achievement"] == 6


def test_the_stored_interface_systems_count_the_notifications_tips_and_achievements(stored):
    interface_file = counts(stored["notifications-feedback-tips"])
    assert interface_file[("NotificationConfiguration", "")] == 163 and interface_file[("InfoTip", "")] == 518
    assert interface_file[("InfoLayerIcon", "")] == 63
    achievements = counts(stored["achievements-store"])
    assert achievements[("Achievement", "")] == 191 and achievements[("UplayAction", "")] == 7
    assert achievements[("UplayProduct", "")] == 12 and achievements[("UplayReward", "")] == 12
    assert participant(stored["achievements-store"], "=AchievementPoints")["templates"] == {"AchievementReward": 12}
