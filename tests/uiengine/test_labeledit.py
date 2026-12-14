"""What an edit of a label's text in place writes (``uiengine.labeledit``), decided per label in the order the
preview shows a text, and the project's lines laid over the game's in ``uifiles.CUiFiles``."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiedit.uieditfakes import scene_instance

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine import elements, labeledit, labels, uifiles
from annotoolbox.uiengine.labeledit import ETextTarget, STextTarget

LOCA = "A010 D068 1398 4305"
LINE = int("A010D06813984305", 16) - (1 << 64)


def _ctx(lines: dict[str, str], live: dict | None = None):
    files = SimpleNamespace(text_of=lambda loca, language="english": lines.get(loca))
    return SimpleNamespace(m_live_text=live or {}, m_files=files, m_language="english")


def _label(text: str = "", loca: str = "") -> dict:
    node = scene_instance("41a404e5", "Caption")
    if text:
        phoenixedit.set_field(node, "Text", text)
    if loca:
        phoenixedit.set_field(node, "LocalizationId", loca)
    return node


def test_a_label_that_shows_a_line_edits_that_line_in_the_previews_language():
    ctx = _ctx({LOCA: "Tom & {Jerry}"})
    found = labeledit.target(ctx, _label("!Headline", LOCA), {})
    assert found == STextTarget(ETextTarget.LINE, "Tom & {Jerry}", LINE, "english")  # as written, nothing filled
    written = {(labels.TEXT,): "!x", (labels.LOCALIZATION_ID,): LOCA}  # a binding gives the id: still that line
    assert labeledit.target(ctx, _label(), written).line == LINE
    assert labeledit.target(ctx, _label("x", LOCA), {(labels.TEXT,): "bound"}).kind is ETextTarget.LINE  # the id wins


def test_a_label_with_a_stored_text_edits_its_own_field():
    ctx = _ctx({})
    assert labeledit.target(ctx, _label("!Headline"), {}) == STextTarget(ETextTarget.TEXT, "!Headline")
    assert labeledit.target(ctx, _label("!Headline"), None) == STextTarget(ETextTarget.TEXT, "!Headline")  # no record
    assert labeledit.target(ctx, _label(), {}) == STextTarget(ETextTarget.TEXT, "")  # an empty label: its text
    unknown = labeledit.target(ctx, _label("kept", "0000 0000 0000 0001"), {})  # an id the game has no line for
    assert unknown == STextTarget(ETextTarget.TEXT, "kept")
    cleared = labeledit.target(_ctx({LOCA: "line"}), _label("kept", LOCA), {(labels.LOCALIZATION_ID,): ""})
    assert cleared.kind is ETextTarget.TEXT  # a binding cleared the id: the stored text shows


def test_a_text_a_binding_or_the_game_writes_is_not_edited():
    ctx = _ctx({})
    assert labeledit.target(ctx, _label("stored"), {(labels.TEXT,): "Marcia"}) == STextTarget(
        ETextTarget.BOUND, "Marcia"
    )
    assert labeledit.target(ctx, _label("stored"), {(labels.TEXT,): ""}).kind is ETextTarget.BOUND  # kept empty by it
    node = _label("stored", LOCA)
    guid = elements.SElement(node, "label").guid
    live = _ctx({LOCA: "line"}, {guid: "LIVE 42"})  # the running game's text is held for the label
    assert labeledit.target(live, node, {}).kind is ETextTarget.BOUND


def test_the_decision_follows_what_the_label_shows():
    """Whatever the target, the editor starts with the text ``label_text`` shows (a line and a text without
    expressions here), so the two rules cannot drift apart unnoticed."""
    cases = [
        ({LOCA: "Line"}, _label("Stored", LOCA), {}),
        ({}, _label("Stored"), {}),
        ({}, _label("Stored"), {(labels.TEXT,): "Bound"}),
        ({LOCA: "Line"}, _label(), {(labels.TEXT,): "Bound", (labels.LOCALIZATION_ID,): LOCA}),
    ]
    for lines, node, values in cases:
        ctx = _ctx(lines)
        assert labeledit.target(ctx, node, values).text == labels.label_text(ctx, node, values)


def test_a_line_typed_back_to_the_games_own_is_no_line_of_the_project():
    assert labeledit.line_to_write("Wood", "Timber") == "Timber"
    assert labeledit.line_to_write("Wood", "Wood") is None
    assert labeledit.line_to_write(None, "New") == "New" and labeledit.line_to_write(None, "") == ""


def test_a_line_id_is_read_as_the_games_write_it():
    assert uifiles.line_id(LOCA) == LINE and uifiles.line_id("12345") == 12345  # 117's hex, 1800's decimal
    assert uifiles.line_id("") is None and uifiles.line_id("no id") is None and uifiles.line_id(None) is None


def test_the_projects_lines_lie_over_the_games_and_come_off_again(ui_tree):
    files = uifiles.CUiFiles(ui_tree)
    assert files.text_of(LOCA) == "Tom & Jerry" and files.game_texts()[LINE] == "Tom & Jerry"
    files.set_line_edits({"english": {LINE: "Tom und Jerry", 7: "new"}, "german": {}})
    assert files.text_of(LOCA) == "Tom und Jerry" and files.texts()[7] == "new"
    assert files.game_texts()[LINE] == "Tom & Jerry" and 7 not in files.game_texts()  # the game's own stay
    files.set_line_edit("english", LINE, "Tom, Jerry")
    assert files.text_of(LOCA) == "Tom, Jerry"
    files.set_line_edit("english", LINE, None)
    assert files.text_of(LOCA) == "Tom & Jerry" and files.texts()[7] == "new"
    files.set_line_edits({})
    assert files.texts() is files.game_texts()
