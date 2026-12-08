"""``uiengine/textnumbers``: sample numbers as a language writes them, for a variable whose number format says its kind
and a field the data classes type as a number; without evidence the filler stays. Synthetic texts only."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, root_node, scene_instance, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import (
    gamedata,
    labels,
    layout,
    listlayout,
    placeholders,
    textnumbers,
    uifiles,
    viewmodels,
)
from annotoolbox.uiengine.viewmodels import SClassDef, SFieldDef

FIELD = 0x2B2357A9
WIDGET = str(uuid.uuid5(uuid.NAMESPACE_URL, "typed-number"))


class FakeTexts:
    """Each language's lines: a number written in thousands, the percent line and the unit lines."""

    LINES = {
        "english": {1: "worth 25,000 coins", textnumbers.PERCENT_LINE: "%", textnumbers.MINUTE_LINE: "min",
                    textnumbers.SECOND_LINE: "s", 7: "Saved {:.0f} minutes ago"},
        "german": {1: "Waren im Wert von 25.000", textnumbers.PERCENT_LINE: " %",
                   textnumbers.MINUTE_LINE: " Min.", textnumbers.SECOND_LINE: " s",
                   7: "Vor {:.0f} Minuten gespeichert"},
        "french": {1: "pour 25 000 deniers"},
    }  # fmt: skip

    def texts(self, language: str) -> dict[int, str]:
        return self.LINES.get(language, {})


@pytest.mark.parametrize(
    ("language", "integer", "decimal", "percent", "duration"),
    [
        ("english", "123,456", "1,234.5", "45%", "12min 34s"),
        ("german", "123.456", "1.234,5", "45 %", "12 Min. 34 s"),
        ("french", "123 456", "1 234,5", "45%", "12 min 34 s"),
    ],
)
def test_a_number_is_written_as_the_languages_texts_write_it(language, integer, decimal, percent, duration):
    files = FakeTexts()
    assert textnumbers.number(files, language) == integer
    assert textnumbers.number(files, language, 4, 1) == decimal
    assert textnumbers.formatted(files, language, "percentage") == percent
    assert textnumbers.formatted(files, language, "Duration") == duration


@pytest.mark.parametrize(
    ("name", "shown"),
    [
        ("Rounded", "12.345"), ("RoundedLimit3", "123"), ("RoundedLong", "123.456"), ("SignedRounded", "+12.345"),
        ("DecimalLimit3", "123,5"), ("Currency", "1.234,56"), ("time", "12:34:56"), ("SignedPercentage", "+45 %"),
        ("TimeStamp", None), ("RomanNumeral", None),
    ],
)  # fmt: skip
def test_each_number_format_gives_its_kind_and_an_unknown_one_none(name, shown):
    assert textnumbers.formatted(FakeTexts(), "german", name) == shown


def test_a_variable_is_filled_only_where_its_kind_is_known():
    files = FakeTexts()
    assert textnumbers.variable(files, "german", ":.0f", "") == "12"
    assert textnumbers.variable(files, "german", ":.1f", "") == "12,5"
    for expression in ("", "0", "Online.SecondsUntilDesyncRecoverStart"):
        assert textnumbers.variable(files, "german", expression, "") is None, expression


@pytest.mark.parametrize(("language", "line"), [("english", "Saved {:.0f} minutes ago"),
                                                ("german", "Vor {:.0f} Minuten gespeichert")])  # fmt: skip
def test_the_preview_keeps_a_texts_variables_as_written_until_samples_are_switched_on(language, line):
    ctx = SimpleNamespace(m_files=FakeTexts(), m_language=language, m_variables="written")
    assert labels.expressions(ctx, line) == line
    assert labels.expressions(ctx, "{Money ~Rounded} {} {Name}") == "{Money ~Rounded} {} {Name}"
    ctx.m_variables = "sample"
    assert labels.expressions(ctx, line) == line.replace("{:.0f}", "12")  # the game's words, the parameter filled
    assert labels.expressions(ctx, "{} of {Name}: {Share~percentage}").startswith("{} of {Name}: 45")
    ctx.m_variables = ""  # the layout checks: their stand-ins, as before
    assert labels.expressions(ctx, "{Money ~Rounded}") == labels.EXPRESSION_NUMBER


def test_the_declared_type_follows_the_classes_the_path_names():
    classes = {
        "rdgs.CScene": SClassDef("rdgs.CScene", [SFieldDef("Ship", "rdgs.CShip", "child")]),
        "rdgs.CShip": SClassDef("rdgs.CShip", [SFieldDef("Cargo", "integer", "value")]),
        "rdgs.COther": SClassDef("rdgs.COther", [SFieldDef("Cargo", "string", "value")]),
    }
    assert textnumbers.declared_type(classes, ["Ship", "Cargo"]) == "integer"
    assert textnumbers.declared_type(classes, ["Cargo"]) is None  # the classes do not agree
    assert textnumbers.declared_type(classes, ["Nothing"]) is None


def _label_text(tmp_path, declared: str, language: str = "german"):
    """What a label shows that a binding fills from a game field of the declared type."""
    root = root_node(WIDGET)
    label = scene_instance("41a404e5", "Value", (0.0, 0.0, 0.0))
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    wf.add_instance(label)
    wf.add_property("Data", "gameobject")
    wf.bind(wf.end(None, [wf.m_unique_ids["Data"], FIELD]), wf.end(label, [phoenixedit.BUILTIN["Text"]]))
    wf.finish("typed-number")
    scene = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(scene, "ReferenceSize", (1920.0, 1080.0))
    placing = phoenixedit.CWidgetFile(SCHEMA, scene, versions=VERSIONS)
    placing.add_instance(template_container("Top", WIDGET))
    placing.finish("typed-scene")
    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    (gen / WIDGET).write_bytes(_write("WI", root))
    (gen / "scene").write_bytes(_write("SC", scene))
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    files.texts = FakeTexts().texts
    samples = viewmodels.CSamples()
    samples.m_should_fill = True
    ctx = layout.CContext(files, samples)
    ctx.m_language = language
    game = gamedata.CGameData(gamedata.CAssets.from_xml({}), gamedata.CFieldTable({FIELD: "Cargo"}), language=language)
    game.m_data_classes = {"rdgs.CShip": SClassDef("rdgs.CShip", [SFieldDef("Cargo", declared, "value")])}
    gamedata.attach(ctx, game)
    frame = layout.place("scene", files.root("scene"), ctx)
    return next(item.text for item in frame.items if item.kind == "text")


@pytest.mark.parametrize(("declared", "shown"), [("integer", "123.456"), ("number", "1.234,5")])
def test_a_field_typed_as_a_number_shows_a_sample_number_of_its_kind(tmp_path, declared, shown):
    found = _label_text(tmp_path, declared)
    assert found == shown
    assert placeholders.is_filler(textnumbers.CTypedSample(found, "integer"))  # the baseline may still replace it


def test_without_evidence_the_filler_stays(tmp_path):
    assert _label_text(tmp_path, "string") in placeholders.FILLERS


@pytest.mark.parametrize(
    ("language", "recorded", "shown"),
    [
        ("german", "1.416", "1.234"),
        ("english", "1.416", "1,234"),
        ("english", "2.310/2.310", "1,234/1,234"),
        ("german", "-5\xa0%", "-1\xa0%"),
        ("english", "+40 %", "+12%"),
        ("german", "01:00", "12:12"),
        ("english", "1.0", "1.5"),
        ("german", "999", "123"),
        ("german", "+-4", "+-1"),
    ],
)
def test_a_recorded_number_keeps_only_its_shape(language, recorded, shown):
    assert textnumbers.shaped(FakeTexts(), language, recorded) == shown


def test_a_list_nothing_is_known_of_has_its_one_stored_item():
    samples = viewmodels.CSamples()
    samples.m_should_fill = True
    assert listlayout.element_count(samples, "f:g") == 1
    assert listlayout.element_count(samples, "f:g", {listlayout.RECORDED: 4}) == 4
    samples.seed("f:g/30000001/90000006", "row")
    assert listlayout.element_count(samples, "f:g") == 7  # the file's own rows
    assert listlayout.element_count(samples, "f:g", {listlayout.RECORDED: 4}) == 7  # a recording replaces no row
    samples.m_values["f:g/30000001/90000008"] = "set by hand"
    assert listlayout.element_count(samples, "f:g", {listlayout.RECORDED: 4}) == 9
