from tests.mod.sheet2205fakes import sheet_tree

from annotoolbox.gamedata.patterns.game2205 import pattern2205, patternkind2205, patternsystem2205
from annotoolbox.gamedata.patterns.game2205.systems import dominance, military, ports, quests, sectors, voting

MODULES = (ports, sectors, dominance, military, quests, voting)
NAMES = {
    "spaceports": "ports",
    "distribution-centers": "ports",
    "sectors": "sectors",
    "sector-effects": "sectors",
    "sector-projects": "sectors",
    "dominance": "dominance",
    "economic-warfare": "dominance",
    "espionage": "dominance",
    "military": "military",
    "special-actions": "military",
    "quests": "quests",
    "quest-logic": "quests",
    "quest-objects": "quests",
    "quest-pools": "quests",
    "session-story": "quests",
    "voting": "voting",
}
QUEST = (
    "<Group><Assets><Asset><Template>Quest</Template><Values><Standard><GUID>31</GUID><Name>counter quest</Name></Standard>"
    "<Quest><WinConditions><Item><Trigger><Template>AutoCreateTrigger</Template><Values><Trigger><TriggerCondition>"
    "<Template>ConditionPlayerCounter</Template><Values><ConditionPlayerCounter><PlayerCounter>Population</PlayerCounter>"
    "<CounterAmount>3</CounterAmount></ConditionPlayerCounter></Values></TriggerCondition></Trigger></Values></Trigger>"
    "</Item></WinConditions><OnQuestSucceeded><Template>Actions</Template><Values><ActionList><Actions><Item><Action>"
    "<Template>ActionUnlockAsset</Template><Values><ActionUnlockAsset /></Values></Action></Item></Actions></ActionList>"
    "</Values></OnQuestSucceeded></Quest></Values></Asset></Assets></Group>"
)


def system_of(name):
    return next(system for module in MODULES for system in module.SYSTEMS if system.name == name)


def stored(name):
    file = patternsystem2205.read(name)
    assert file is not None, name
    return file


def tag(name, tag_name):
    return next(row for row in stored(name)["participants"] if row["tag"] == tag_name)


def group(name, template):
    return next(row for row in stored(name)["features"] if row["template"] == template)


def built(system, sheet):
    return patternsystem2205.build(system, patternsystem2205.collect(sheet, [system])[system.name], "x")


def test_the_sixteen_systems_are_found_with_their_areas_and_state_what_they_hold():
    found = {system.name: system.area for system in patternsystem2205.discover()}
    assert {name: found[name] for name in NAMES} == NAMES
    for module in MODULES:
        assert all(system.facts and system.tags and system.features for system in module.SYSTEMS)


def test_every_kind_a_system_names_is_one_of_the_sheets_kinds():
    kinds = {kind.name for kind in patternkind2205.discover()}
    for module in MODULES:
        for system in module.SYSTEMS:
            assert system.kinds and set(system.kinds) <= kinds, system.name


def test_a_condition_and_an_action_in_a_quest_tree_are_found_by_their_template_names():
    sheet = pattern2205.load(sheet_tree(**{"data/config/game/asset/quests.xml": QUEST}), "1.8 data18")
    file = built(system_of("quest-logic"), sheet)
    condition = next(row for row in file["participants"] if row["tag"] == "=ConditionPlayerCounter")
    assert condition["assets"] == 1 and condition["templates"] == {"Quest": 1}
    assert next(row for row in file["participants"] if row["tag"] == "=ActionUnlockAsset")["assets"] == 1
    counter = next(row for row in file["participants"] if row["tag"] == "PlayerCounter")
    assert counter["values"] == {"Population": 1} and counter["templates"] == {"Quest": 1}


def test_the_quests_system_groups_the_quest_by_its_family_and_lists_an_unused_tag_with_no_assets():
    sheet = pattern2205.load(sheet_tree(**{"data/config/game/asset/quests.xml": QUEST}), "1.8 data18")
    file = built(system_of("quests"), sheet)
    assert [(row["template"], row["assets"]) for row in file["features"]] == [("Quest", 1)]
    unused = next(row for row in file["participants"] if row["tag"] == "FakeReward")
    assert unused["assets"] == 0 and unused["templates"] == {}


def test_an_install_without_assets_gives_every_system_empty_groups_and_no_hits():
    empty = {
        "data/config/game/asset/objects/buildings.xml": "<Group />",
        "data/config/game/asset/quests.xml": "<Group />",
    }
    sheet = pattern2205.load(sheet_tree(**empty), "1.8 data18")
    for name in NAMES:
        file = built(system_of(name), sheet)
        assert file["features"] == [] and all(row["assets"] == 0 for row in file["participants"]), name


def test_the_ports_in_the_install():
    assert group("spaceports", "SpacePort")["assets"] == 16 and group("spaceports", "Sector")["assets"] == 18
    assert tag("spaceports", "CanTransferEnergy")["templates"] == {"SpacePort": 4}
    assert tag("spaceports", "StartSpacePort")["templates"] == {"Sector": 9}
    assert tag("spaceports", "StartNextUpgradeImmediately")["assets"] == 0  # in the schema, set by no asset
    assert tag("spaceports", "SimulatedUpgrade")["templates"]["Geyser"] == 33  # shared with bridges and geysers
    assert group("distribution-centers", "DistributionBuilding")["assets"] == 4
    supply = tag("distribution-centers", "ValidForDifficultyDCOutput")
    assert (
        supply["values"] == {"Plenty": 9, "Medium": 9, "Spare": 9}
        and tag("distribution-centers", "NetworkBase")["assets"] == 4
    )


def test_the_sectors_their_effects_and_their_projects_in_the_install():
    assert group("sectors", "Sector")["assets"] == 18 and tag("sectors", "PossibleSessions")["assets"] == 14
    assert tag("sectors", "=ConditionSectorOwner")["assets"] == 11
    effects = {row["template"]: row["assets"] for row in stored("sector-effects")["features"]}
    assert effects == {
        "MilitarySectorEffect": 9,
        "PermanentSectorEffect": 63,
        "ScalingCost": 4,
        "TemporarySectorEffect": 9,
    }
    assert tag("sector-effects", "SectorEffectType")["values"]["HackerAttack"] == 4
    assert tag("sector-effects", "BuildingEffect")["templates"]["DominanceEffect"] == 150  # one shape in three systems
    projects = {row["template"]: row["assets"] for row in stored("sector-projects")["features"]}
    assert projects["BalanceProject"] == 9 and projects["PickupProject"] == 14 and projects["OrnamentalProject"] == 9
    assert tag("sector-projects", "OrnamentLink")["values"]["StatueOfLiberty"] == 4


def test_the_corporate_war_systems_in_the_install():
    assert (
        group("dominance", "DominanceEffect")["assets"] == 150
        and group("dominance", "DominanceQuestCompetitor")["assets"] == 25
    )
    assert tag("dominance", "IndustryDominanceOperator")["values"] == {"LessThan": 30}
    assert tag("dominance", "CorporationEffect")["templates"]["ScienceEffect"] == 71  # the research effects' block
    assert (
        group("economic-warfare", "ShareMarket")["assets"] == 1
        and group("economic-warfare", "CorporationProfile")["assets"] == 7
    )
    assert {row["template"] for row in stored("espionage")["features"]} == {
        "BadRating",
        "Cyberattack",
        "EspionageFeature",
        "Innovation",
        "Insider",
        "ProductRecall",
    }
    assert tag("espionage", "SecurityLevelStates")["assets"] == 1 and tag("espionage", "IsAlwaysSuccessful")[
        "templates"
    ] == {"Insider": 1}


def test_the_military_and_the_special_actions_in_the_install():
    assert (
        group("military", "MilitaryGroup")["assets"] == 109 and group("military", "MilitaryDifficulty")["assets"] == 13
    )
    assert tag("military", "MilitarySpawningRule")["templates"] == {"MilitarySectorEffect": 9}
    actions = [
        row["template"] for row in stored("special-actions")["features"] if row["template"].startswith("SpecialAction")
    ]
    assert len(actions) == 9 and group("special-actions", "SpecialActionUpgrade")["assets"] == 78
    assert tag("special-actions", "DefaultCharges")["assets"] == 0
    assert tag("special-actions", "UpgradeStats")["assets"] > 100  # not special to the actions
    assert tag("special-actions", "=ConditionEventSpecialActionUsed")["templates"]["EventQuestOptional"] == 108


def test_the_quests_their_logic_objects_pools_and_story_in_the_install():
    families = {row["template"]: row["assets"] for row in stored("quests")["features"]}
    assert families["OptionalQuest"] == 628 and families["MainQuest"] == 29 and families["EventQuestOptional"] == 360
    assert tag("quests", "WinConditionCompletionOrder")["values"] == {"Linear": 127, "MutuallyExclusive": 30}
    assert (
        tag("quest-logic", "=ConditionPlayerCounter")["assets"] > 1000
        and group("quest-logic", "Trigger")["assets"] == 173
    )
    assert tag("quest-logic", "ConditionQuestStateStates")["values"]["Reached"] == 35
    assert (
        group("quest-objects", "Scanner")["assets"] == 20
        and tag("quest-objects", "=ConditionTowBoatQuest")["assets"] == 237
    )
    assert group("quest-pools", "QuestPool")["assets"] == 71 and group("quest-pools", "RewardPool")["assets"] == 54
    assert (
        group("session-story", "SessionStoryQuest")["assets"] == 287
        and tag("session-story", "TeaserText")["assets"] == 0
    )


def test_the_voting_in_the_install():
    file = stored("voting")
    assert group("voting", "VotingOption")["assets"] == 5 and group("voting", "BuildingModule")["assets"] == 64
    assert (
        group("voting", "CraftingItem")["assets"] == 16
        and tag("voting", "PermissionCost")["templates"]["BuildingModule"] == 64
    )
    assert tag("voting", "=ConditionVotingPeriod")["assets"] == 3 and file["facts"]
