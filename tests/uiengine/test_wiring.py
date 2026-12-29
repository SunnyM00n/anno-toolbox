"""The view model lens without Qt: wiring states, the project's fields of ours, the request text, and what a new binding's
source offers first (the engine's fields in the scene's context, then the file's own)."""

from __future__ import annotations

from annotoolbox.uiengine import wiring
from annotoolbox.uiengine.viewmodels import CScriptList, CViewModels, SClassDef, SFieldDef, SReadout

ROOT = SClassDef(
    "rdgs.CMenuData",
    [
        SFieldDef("Title", "string", "value"),
        SFieldDef("Items", "rdgs.CItem[]", "array"),
        SFieldDef("Header", "rdgs.CHeader", "child"),
        SFieldDef("Unknown", "int", "value"),
    ],
)
HEADER = SClassDef(
    "rdgs.CHeader", [SFieldDef("Caption", "string", "value"), SFieldDef("Back", "rdgs.CMenuData", "child")]
)
MODELS = CViewModels([ROOT, HEADER])
NAMES = {1: "Title", 2: "Items", 3: "Header", 4: "Caption", 5: "Back"}


def test_the_engines_fields_are_offered_as_paths_below_the_data_object_with_children_followed_and_arrays_left():
    found = wiring.engine_offers(MODELS, ROOT, NAMES, (9,))
    assert [(offer.label, offer.path) for offer in found] == [("Title", (9, 1)), ("Header.Caption", (9, 3, 4))]
    assert {offer.state for offer in found} == {
        wiring.ENGINE
    }  # a field without an id ("Unknown") and arrays are left out


def test_a_name_the_table_gives_to_two_ids_is_not_offered_and_nothing_is_offered_without_a_class():
    assert wiring.engine_offers(MODELS, ROOT, {1: "Title", 7: "Title"}, (9,)) == []
    assert wiring.engine_offers(MODELS, None, NAMES) == [] and wiring.engine_offers(None, ROOT, NAMES) == []


def test_a_child_that_leads_back_to_its_parent_is_followed_once():
    assert [offer.label for offer in wiring.engine_offers(MODELS, ROOT, NAMES)] == ["Title", "Header.Caption"]


def test_the_wiring_state_is_seen_wired_or_declared():
    calls = {"stats.population"}
    assert wiring.state_of(wiring.SOwnField("a", signal="stats.population"), calls) == wiring.WIRED
    assert wiring.state_of(wiring.SOwnField("a", signal="stats.later"), calls) == wiring.DECLARED
    assert wiring.state_of(wiring.SOwnField("a"), calls) == wiring.DECLARED
    assert wiring.state_of(wiring.SOwnField("a", seen_build="7", seen_date="2026-12-24"), calls) == wiring.SEEN


def test_the_own_model_declares_a_field_once_marks_it_seen_and_keeps_across_a_save(tmp_path):
    own = wiring.COwnModel()
    own.declare(wiring.SOwnField("Mood", "Float32", "stats.mood"))
    for taken in ("Mood", " "):
        try:
            own.declare(wiring.SOwnField(taken))
        except ValueError:
            continue
        raise AssertionError(taken)
    own.mark_seen("Mood", "391198200", "2026-12-24")
    own.set_signal("Mood", "stats.other")
    own.save(tmp_path / "sub" / "own.json")
    again = wiring.COwnModel.load(tmp_path / "sub" / "own.json")
    assert again.m_fields == own.m_fields and again.m_fields["Mood"].seen_build == "391198200"
    assert again.request("Mood") == "field Mood (Float32); set by stats.other"
    again.remove("Mood")
    assert again.m_fields == {}


def test_a_missing_or_broken_model_file_is_empty(tmp_path):
    assert wiring.COwnModel.load(tmp_path / "none.json").m_fields == {}
    for text in ("{", "[]", '{"fields": [1]}', '{"fields": {"a": 1}}'):
        (tmp_path / "bad.json").write_text(text, encoding="utf-8")
        assert wiring.COwnModel.load(tmp_path / "bad.json").m_fields == {}


def test_the_engine_comes_first_in_a_sources_offers_then_the_files_own_with_their_state():
    own = wiring.COwnModel([wiring.SOwnField("Mood", signal="stats.mood")])
    found = wiring.offers(MODELS, ROOT, NAMES, [("Mood", "Float32"), ("Plain", "Int32")], own, {"stats.mood"}, (9,))
    assert [(offer.kind, offer.label, offer.state) for offer in found] == [
        ("engine", "Title", wiring.ENGINE),
        ("engine", "Header.Caption", wiring.ENGINE),
        ("own", "own.Mood", wiring.WIRED),
        ("own", "own.Plain", wiring.DECLARED),
    ]


def test_the_signals_are_the_script_lists_readouts_and_the_fields_that_name_them():
    script = CScriptList(
        [SReadout("stats", "mood", "readout", (), (), ""), SReadout("stats", "go", "action", (), (), "")]
    )
    assert wiring.signals_of(script) == {"stats.mood()"} and wiring.signals_of(None) == frozenset()
    own = wiring.COwnModel([wiring.SOwnField("A", signal="stats.mood()"), wiring.SOwnField("B")])
    assert wiring.setters_of(own, "stats.mood()") == ["A"]
