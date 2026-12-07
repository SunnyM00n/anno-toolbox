"""An infotip's card: the game's definition with its texts, the asset's name and description, the templates it includes
and the expressions only the running game answers."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiengine.infotipfakes import asset, context, element

from annotoolbox.uiengine import infotips

LINE_GRANARY, LINE_BODY, LINE_CAPACITY = 1000000000111, 1000000000222, 1000000000333


def request(definition: int, ref: int = 0):
    return SimpleNamespace(definition=definition, ref=ref, hit=None)


def test_a_definition_gives_rows_from_the_games_texts_with_tags_dropped():
    ctx = context({1: [element("Headline", text_id=LINE_GRANARY), element("Paragraph", text_id=LINE_BODY),
                       element("SeparatorLine"), element("TextValue", text_id=LINE_CAPACITY, value="30")]})  # fmt: skip
    found = infotips.card(ctx, request(1))
    assert [(row.style, row.text, row.value) for row in found.rows] == [
        ("headline", "Granary", ""),
        ("paragraph", "Stores grain.", ""),
        ("line", "", ""),
        ("value", "Capacity", "30"),
    ]
    assert found.held_back == 0 and found.plain() == "Granary\nStores grain.\nCapacity: 30"


def test_the_assets_name_and_description_fill_the_expressions_that_name_it():
    ctx = context(
        {2: [element("Headline", text="{AssetData(RefGuid).Text}"),
             element("Paragraph", text="{ToolOneHelper:GetInfoDescription(RefGuid)}"),
             element("Subline", text="{AssetData(5000).Text}")]},
        {5000: asset(5000, "Forum"), 6000: asset(6000, "Granary", LINE_BODY)},
    )  # fmt: skip
    found = infotips.card(ctx, request(2, ref=6000))
    assert [row.text for row in found.rows] == ["Granary", "Stores grain.", "Forum"]
    assert found.held_back == 0


def test_an_expression_only_the_running_game_answers_stays_as_written_and_is_counted():
    ctx = context({3: [element("TextValue", text="Stock", value="{Selection.Object.Storage:GetAmount()}"),
                       element("Paragraph", text="{AssetData(RefGuid).Text} {Other.Thing}")]})  # fmt: skip
    found = infotips.card(ctx, request(3, ref=0))
    assert found.rows[0].value == "{Selection.Object.Storage:GetAmount()}"
    assert found.rows[1].text == "{AssetData(RefGuid).Text} {Other.Thing}"  # no asset to name: none made up
    assert found.held_back == 3


def test_a_template_element_includes_the_tip_it_names_and_a_loop_ends():
    ctx = context({4: [element("Headline", text="Outer"), element("Template", template=5)],
                   5: [element("Paragraph", text="Inner"), element("Template", template=5)]})  # fmt: skip
    found = infotips.card(ctx, request(4))
    assert [row.text for row in found.rows][:2] == ["Outer", "Inner"]
    assert len(found.rows) < 30  # the template that includes itself stops at the depth limit


def test_an_element_that_holds_no_text_draws_no_row_but_nesting_is_followed():
    ctx = context({6: [element("Container", children=(element("Paragraph", text="Deep"), element("Image"))),
                       element("Paragraph")]})  # fmt: skip
    assert [row.text for row in infotips.card(ctx, request(6)).rows] == ["Deep"]


def test_the_minimum_width_is_the_balancing_assets_and_zero_without_it():
    balancing = (
        "<Asset><Template>InfoTipBalancing</Template><Values><InfoTipBalancing>"
        "<InfoTipMinWidth>320</InfoTipMinWidth></InfoTipBalancing></Values></Asset>"
    )
    tips = {7: [element("Paragraph", text="x")]}
    assert infotips.card(context(tips, {infotips.BALANCING_GUID: balancing}), request(7)).min_width == 320.0
    assert infotips.card(context(tips), request(7)).min_width == 0.0
    assert infotips.min_width(SimpleNamespace()) == 0.0


def test_elements_with_a_visibility_condition_show_and_are_counted_as_unchecked():
    ctx = context({8: [element("Paragraph", text="always"), element("Paragraph", text="sometimes", is_conditional=True),
                       element("Container", is_conditional=True, children=(element("Paragraph", text="inner"),))]})  # fmt: skip
    found = infotips.card(ctx, request(8))
    assert [row.text for row in found.rows] == ["always", "sometimes", "inner"] and found.unchecked == 2
