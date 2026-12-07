"""The info tip a resting pointer shows: the tip of the widget under it built from the game's definition, an area's tips
as one card, and the lines of the old fallback where the game has no definition."""

from __future__ import annotations

from tests.uiengine.components.interactionfakes import frame_of, hit
from tests.uiengine.infotipfakes import asset, context, element

from annotoolbox.uiengine import playinput
from annotoolbox.uiengine.components import infotiparea as a
from annotoolbox.uiengine.components import interaction as ids
from annotoolbox.uiengine.components import interactions, tipshow

TIP_A, TIP_B, AREA = 2, 3, 4
LINE_GRANARY, LINE_BODY = 1000000000111, 1000000000222


def tip_widget(name: str, uid: int, definition: int, **values):
    return hit(
        name, {(uid, a.TIP_GUID): definition, **{(uid, getattr(a, key)): found for key, found in values.items()}}
    )


def test_the_widget_under_the_pointer_shows_its_definitions_card_where_it_hangs(carries):
    carries("Button", {ids.INFO_TIP: TIP_A})
    button = tip_widget("Button", TIP_A, 77, TIP_REF=500, TIP_ALIGNMENT=0x59E5E38C)
    ctx = context({77: [element("Headline", text="{AssetData(RefGuid).Text}"), element("Paragraph", text_id=LINE_BODY)]},
                  {500: asset(500, "Granary")})  # fmt: skip
    shown = tipshow.shown_tip(ctx, frame_of(button), interactions.SSession(), [button])
    assert shown.card.plain() == "Granary\nStores grain."
    assert shown.request.definition == 77 and shown.request.tip_alignment == "Left"


def test_a_widget_whose_definition_the_game_lacks_shows_the_name_and_description_of_its_asset(carries):
    carries("Button", {ids.INFO_TIP: TIP_A})
    button = tip_widget("Button", TIP_A, 999, TIP_REF=600)
    ctx = context({1: [element("Paragraph", text="unrelated")]}, {600: asset(600, "Forum", LINE_BODY)})
    shown = tipshow.shown_tip(ctx, frame_of(button), interactions.SSession(), [button])
    assert shown.card.plain() == "Forum\nStores grain."


def test_a_tip_hangs_on_the_area_that_has_its_id_and_shows_alone(carries):
    carries("Area", {ids.INFO_TIP_AREA: AREA})
    carries("First", {ids.INFO_TIP: TIP_A})
    carries("Second", {ids.INFO_TIP: TIP_B})
    first = tip_widget("First", TIP_A, 10, TIP_ID=a.ID_ENTRIES[0])
    second = tip_widget("Second", TIP_B, 20, TIP_ID=a.ID_ENTRIES[1])
    area = hit("Area", {(AREA, a.IDS[0]): True, (AREA, a.IDS[1]): True}, at=(300.0, 40.0), size=(50.0, 20.0))
    ctx = context({10: [element("Headline", text="One")], 20: [element("Headline", text="Two")]})
    frame = frame_of(first, second, area)
    shown = tipshow.shown_tip(ctx, frame, interactions.SSession(), [first, second])
    assert shown.card.plain() == "Two" and shown.request.area == (300.0, 40.0, 350.0, 60.0)  # one tip, the front one
    assert tipshow.shown_tip(ctx, frame, interactions.SSession(), [area]) is None  # an area is no source


def test_an_enabled_blocker_hides_the_tip_and_the_object_stand_in_too(carries):
    carries("Tip", {ids.INFO_TIP: TIP_A})
    carries("Shield", {playinput.BLOCKER: AREA})
    tipped = tip_widget("Tip", TIP_A, 10)
    shield = hit("Shield", {(AREA, playinput.BLOCKER_ENABLED): True})
    ctx = context({10: [element("Headline", text="One")]})
    session = interactions.SSession()
    assert tipshow.shown_tip(ctx, frame_of(tipped, shield), session, [tipped]).card.plain() == "One"
    assert tipshow.shown_tip(ctx, frame_of(tipped, shield), session, [tipped, shield]) is None


def test_nothing_under_the_pointer_shows_no_tip(carries):
    carries("Plain")
    plain = hit("Plain")
    assert (
        tipshow.shown_tip(
            context({1: [element("Paragraph", text="x")]}), frame_of(plain), interactions.SSession(), [plain]
        )
        is None
    )
