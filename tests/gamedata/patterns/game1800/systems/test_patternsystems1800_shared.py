"""The systems of 1800's reference sheet that the other games have too and the groups no mechanism owned: the stored
files, the kinds they hold and the assets their selectors reach."""

from __future__ import annotations

import json

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game1800 import patternkind1800, patternsystem1800

SHARED = (
    "population-needs", "production", "storage-logistics", "economy", "trade-routes", "military", "seasons-and-weather",
    "incidents", "quests", "notifications", "unlocks-progress", "construction-ai", "items-and-effects",
    "world-and-sessions",
)  # fmt: skip
# the groups whose selectors are exactly the templates of their kinds: the assets of both must be the same number
GROUPS = {
    "construction": ("building-ornament", "building-street", "building-work-area"),
    "ambient-life": ("unit-resident", "unit-animal"),
    "feedback-traffic": ("unit-feedback", "feedback-object"),
    "account-and-setup": ("account-reward", "achievement", "cosmetic"),
    "interface-assets": ("ui-icon", "ui-cursor"),
    "texts": ("text-line",),
    "audio": ("audio-line", "sound-config"),
}
OPEN_KINDS = {"error-message"}  # the developer's error texts: no mechanism


def systems() -> dict:
    return {system.name: system for system in patternsystem1800.discover()}


def kind_assets(kind: str) -> int:
    return json.loads((patterndata.kinds_dir("1800") / f"{kind}.json").read_text(encoding="utf-8"))["assets"]


def test_the_shared_systems_and_the_groups_are_stored_with_their_facts_and_kinds():
    found = systems()
    for name in (*SHARED, *GROUPS, "help-and-tips"):
        stored = patternsystem1800.read(name)
        assert stored is not None and stored["facts"] and stored["features"], name
        assert stored["game_build"].startswith("build "), name
        assert stored["lua"] == [] and stored["kinds"] == list(found[name].kinds), name
    assert len(found) == 48


def test_each_group_reaches_exactly_the_assets_of_its_kinds():
    for name, kinds in GROUPS.items():
        assert systems()[name].kinds == kinds, name
        stored = patternsystem1800.read(name)
        assert sum(row["assets"] for row in stored["features"]) == sum(kind_assets(kind) for kind in kinds), name
    stored = patternsystem1800.read("help-and-tips")
    assert sum(row["assets"] for row in stored["features"]) == kind_assets("help-topic") + 22  # and the tutorial marks


def test_only_the_developers_error_texts_are_in_no_system():
    covered = {kind for system in systems().values() for kind in system.kinds}
    assert {kind.name for kind in patternkind1800.discover()} - covered == OPEN_KINDS


def test_the_collectables_and_picture_puzzles_belong_to_the_quests():
    stored = patternsystem1800.read("quests")
    reached = {row["template"]: row["assets"] for row in stored["features"]}
    assert (
        reached["CollectablePicturePuzzle"] == 227 and reached["PositionMarker"] == 225 and reached["Collectable"] == 94
    )


def test_the_facts_of_a_system_name_no_other_game_and_a_system_names_only_kinds_that_exist():
    known = {kind.name for kind in patternkind1800.discover()}
    for name, system in systems().items():
        assert set(system.kinds) <= known, name
        assert not any(word in fact for fact in system.facts for word in ("117", "2070", "2205")), name
