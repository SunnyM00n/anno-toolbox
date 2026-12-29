"""The systems of 2205's reference sheet for the kinds no system covered (vehicles, construction, fertility, items, scenery,
interface assets, texts, audio, the counter pools and the session markers) and the movies the systems declare."""

from __future__ import annotations

import json

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117.patternsystem117 import SSystem
from annotoolbox.gamedata.patterns.game2205 import patternkind2205, patternsystem2205

NEW_SYSTEMS = {
    "vehicles": ("unit-simple-vehicle", "unit-animal", "unit-inhabitant"),
    "construction": (
        "building-street", "building-ornament", "building-slot", "building-connection", "building-third-party",
        "building-public",
    ),
    "fertility": ("economy-fertility",),
    "items": ("item-fleet", "item-package"),
    "scenery": (
        "scenery-prop", "scenery-feedback-object", "scenery-sound-emitter", "scenery-area", "scenery-camera",
    ),
    "interface-assets": ("ui-icon", "ui-cursor", "ui-minimap-dot", "ui-frame"),
    "texts": ("text-line", "text-pool", "text-no-loca"),
    "audio": ("audio-sound", "audio-text", "audio-text-pool", "audio-bank", "audio-music", "audio-video"),
}  # fmt: skip
DEVELOPER_KINDS = {"test-object", "test-error"}  # developer leftovers: no mechanism, in no system
MARKERS = {
    "StarterObject Dock Point", "StarterObject Enter/Leave Point", "StartpositionMarker", "TradeRouteFeedbackMarker",
    "TradeRouteFeedbackPier",
}  # fmt: skip


def systems() -> dict[str, SSystem]:
    return {system.name: system for system in patternsystem2205.discover()}


def kind_assets(kind: str) -> int:
    path = patterndata.kinds_dir("2205") / f"{kind}.json"
    return json.loads(path.read_text(encoding="utf-8"))["assets"]


def test_every_kind_but_the_developer_ones_is_in_a_system():
    covered = {kind for system in systems().values() for kind in system.kinds}
    every = {kind.name for kind in patternkind2205.discover()}
    assert every - covered == DEVELOPER_KINDS


def test_each_new_system_names_its_kinds_and_holds_their_assets():
    found = systems()
    for name, kinds in NEW_SYSTEMS.items():
        assert found[name].kinds == kinds, name
        stored = patternsystem2205.read(name)
        assert stored is not None and stored["lua"] == [] and stored["facts"], name
        assert stored["game_build"].endswith("data18"), name
        own = sum(row["assets"] for row in stored["features"])
        assert own == sum(kind_assets(kind) for kind in kinds), name  # the selectors reach exactly the kinds' assets


def test_the_counter_pools_join_quest_logic_and_the_session_markers_join_sectors():
    found = systems()
    assert "meta-counter-pool" in found["quest-logic"].kinds and "session-marker" in found["sectors"].kinds
    logic = patternsystem2205.read("quest-logic")
    assert any(row["template"] == "PlayerCounterContextPool" and row["assets"] == 75 for row in logic["features"])
    sectors = patternsystem2205.read("sectors")
    assert sum(row["assets"] for row in sectors["features"] if row["template"] in MARKERS) == kind_assets(
        "session-marker"
    )


def test_a_system_with_movie_patterns_has_its_movies_stored_and_the_energy_ones_are_the_global_bars():
    for name, system in systems().items():
        stored = patternsystem2205.read(name)
        assert ("movies" in stored) == bool(system.movies), name
        if system.movies:
            assert stored["movies"], name  # a pattern that finds no movie is a pattern that no longer fits
    assert patternsystem2205.read("energy")["movies"] == [
        "bar_global_left", "bar_global_right", "bar_info_left", "bar_info_right", "buildings_overview",
        "central_storage", "infotip",
    ]  # fmt: skip
    assert patternsystem2205.read("voting")["movies"] == ["voting"]
