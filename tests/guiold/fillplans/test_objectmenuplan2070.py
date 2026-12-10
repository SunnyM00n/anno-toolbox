"""The object menus' fill plans: the shared head, the open tab, the warehouse's buttons and strip, a special card."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from tests.guiold.guioldfakes import CFakeGame, dialog, find

from annotoolbox.guiold.fillplans import registry
from annotoolbox.guiold.fillplans.planinput import SPlanInput
from annotoolbox.guiold.valuesstate import state_of
from annotoolbox.sources import specialcards2070

HEAD = ["NAME", "CATEGORY"]
STRIP = "WAREHOUSE_INFO_PANEL"
WAREHOUSE = [
    *HEAD,
    "WAREHOUSE_OBJECT_BUTTON",
    "MAIN_CARDS/WARES_PANEL",
    "MAIN_CARDS/ITEMS_PANEL",
    "MAIN_CARDS/PASSIVETRADE_PANEL",
    "PANEL_TABS/WARES_TAB",
    "PANEL_TABS/ITEMS_TAB",
    "PANEL_TABS/TRADE_TAB",
    "TRANSFER_BUTTONS/QUANTITY_ONE",
    "TRANSFER_BUTTONS/QUANTITY_TEN",
    "TRANSFER_BUTTONS/QUANTITY_INF",
    "PASSIVE_CATEGORY_BUTTON",
    "INSTANT_TRADE",
    "LARGE_ACTION_BUTTON_BOX",
    "TRANSFER_BUTTONS",
    *(f"{STRIP}/{name}/{name}_TEXT" for name in ("MAINTENANCE", "ENERGY", "STORAGE", "TRANSPORTERS", "HITPOINTS")),
    "LARGE_ACTION_BUTTON_BOX/TRADE_BUTTON_LARGE",
    "UPGRADE_BUTTON",
]


def _run(tmp_path, name, paths, **state):
    game = CFakeGame(tmp_path)
    return registry.fill(game.m_files, name, game.parse(dialog(paths, {})), game.plan(**state))


def test_the_warehouse_shows_the_open_tab_its_head_buttons_and_the_strip(tmp_path):
    strip = {"maintenance": -5, "energy": -1, "storage": 245, "carts": 1, "hitpoints": 1000, "max_hitpoints": 1000}
    filled = _run(
        tmp_path, "objectmenu_warehouse", WAREHOUSE,
        selected=110, menu_tab="ITEMS", load_quantity=10, can_trade=False, strip=strip,
    )  # fmt: skip
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert [c.path_id for c in find(tree, "MAIN_CARDS").children] == ["ITEMS_PANEL"]
    assert find(tree, "ITEMS_TAB").props["FILLSTATE"] == "Checked"
    assert find(tree, "QUANTITY_TEN").props["FILLSTATE"] == "Checked"
    assert "FILLSTATE" not in find(tree, "QUANTITY_ONE").props
    assert find(tree, "PASSIVE_CATEGORY_BUTTON").props["VISIBLE"] == "0"
    assert find(tree, "LARGE_ACTION_BUTTON_BOX").props["VISIBLE"] == "0"
    assert find(tree, STRIP).props["VISIBLE"] == "1"
    assert find(tree, f"{STRIP}/STORAGE/STORAGE_TEXT").props["TEXT"] == "245"
    assert (
        find(tree, f"{STRIP}/HITPOINTS/HITPOINTS_TEXT").props["TEXT"]
        == '<font color="20D224">1.000</font>/<font color="20D224">1.000</font>'
    )


def test_the_trade_tab_has_the_price_button_and_an_unknown_tab_stays_a_placeholder(tmp_path):
    filled = _run(tmp_path, "objectmenu_warehouse", WAREHOUSE, selected=110, menu_tab="TRADE")
    assert find(filled.dialog, "PASSIVE_CATEGORY_BUTTON").props["VISIBLE"] == "1"
    assert find(filled.dialog, "TRANSFER_BUTTONS").props["VISIBLE"] == "0"  # no quantities among the prices
    wrong = _run(tmp_path, "objectmenu_warehouse", WAREHOUSE, selected=110, menu_tab="MAGIC")
    assert len(find(wrong.dialog, "MAIN_CARDS").children) == 3
    assert [i.value for i in wrong.fills if i.window == "MAIN_CARDS"] == [None]


def test_a_ship_at_the_warehouse_brings_the_tall_trade_button_and_a_full_building_no_upgrade(tmp_path):
    filled = _run(tmp_path, "objectmenu_warehouse", WAREHOUSE, selected=110, can_trade=True, can_upgrade=False)
    assert find(filled.dialog, "TRADE_BUTTON_LARGE").props["VISIBLE"] == "0"
    assert find(filled.dialog, "UPGRADE_BUTTON").props["VISIBLE"] == "0"


def test_the_ark_writes_its_two_headlines_and_moves_no_goods_without_a_ship(tmp_path):
    paths = [*HEAD, "ARK_OBJECT_BUTTON", "MAIN_CARDS/STORAGE_PANEL", "STORAGE_TAB", "TRANSFER_BUTTONS"]
    paths += [f"{name}_HEADLINE/PANEL/LEFT/TEXT" for name in ("SPECIAL_DELIVERY", "WARE")]
    paths += ["LARGE_ACTION_BUTTON_BOX/TRADE_BUTTON_LARGE", "INFO_PANEL"]
    filled = _run(tmp_path, "objectmenu_ark", paths, selected=110, can_trade=False)
    assert not filled.missed, filled.missed
    label = find(filled.dialog, "WARE_HEADLINE/PANEL/LEFT/TEXT")
    assert label.props["TEXTSETTING"]["TEXTGUID"] == "1412021"
    assert find(filled.dialog, "TRANSFER_BUTTONS").props["VISIBLE"] == "0"


def test_the_city_centre_writes_its_totals_over_the_population_page(tmp_path):
    paths = [*HEAD, "OBJECT_BUTTON", "MARKETPLACE_PAGES/POPULATION", "POPULATION_TAB"]
    paths += ["TAX_INCOME", "RESIDENCES", "TAX_INCOME_VALUE", "RESIDENCES_VALUE", "RESULT_VALUE"]
    totals = {"tax": 11835, "houses": 264}
    filled = _run(tmp_path, "objectmenu_marketplace", paths, selected=110, totals=totals, population=5503)
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "TAX_INCOME").props["TEXTSETTING"]["TEXTGUID"] == "1408030"
    assert find(filled.dialog, "TAX_INCOME_VALUE").props["TEXT"] == "11.835"
    assert find(filled.dialog, "RESULT_VALUE").props["TEXT"] == "5.503"


def test_the_lighthouse_checks_its_time_of_day_noon_unless_told(tmp_path):
    paths = [*HEAD, "OBJECT_BUTTON", *(f"BOX/BUTTON{number}" for number in (1, 2, 3, 4))]
    noon = _run(tmp_path, "objectmenu_lighthouse", paths, selected=110)
    assert not noon.missed, noon.missed
    assert find(noon.dialog, "BUTTON4").props["FILLSTATE"] == "Checked"
    night = _run(tmp_path, "objectmenu_lighthouse", paths, selected=110, menu_tab="NIGHT")
    assert find(night.dialog, "BUTTON2").props["FILLSTATE"] == "Checked"
    assert "FILLSTATE" not in find(night.dialog, "BUTTON4").props
    unknown = _run(tmp_path, "objectmenu_lighthouse", paths, selected=110, menu_tab="MAGIC")
    assert [i.value for i in unknown.fills if i.window == "BOX"] == [None]


@pytest.mark.parametrize("name", ["objectmenu_media", "objectmenu_laboratory"])  # the academies: test_panelplan2070
def test_a_building_whose_body_the_program_fills_gets_its_head(tmp_path, name):
    filled = _run(tmp_path, name, [*HEAD, "OBJECT_BUTTON"], selected=110)
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "NAME").props["TEXTSETTING"]["TEXTGUID"] == "110"


def test_no_selection_is_one_placeholder(tmp_path):
    filled = _run(tmp_path, "objectmenu_public", [*HEAD, "PUBLICBUILDING_OBJECT_BUTTON"])
    assert [item.value for item in filled.fills] == [None]


def test_a_special_building_shows_its_card_and_a_power_plant_its_output(tmp_path, monkeypatch):
    monkeypatch.setitem(specialcards2070.CARD_OF, 110, "offshore_wind_park")
    paths = [
        *HEAD,
        "OBJECT_BUTTON",
        "BUILDING_CARDS/HOSPITAL",
        "BUILDING_CARDS/POWER_PLANT/PRODUCT_ANIMATED/PRODUCED_ENERGY",
    ]
    paths += [f"BUILDING_CARDS/POWER_PLANT/IMAGE_CARDS/{name}" for name in ("WINDPARK", "OFFSHORE_WINDPARK")]
    paths += ["STOPPRODUCTION", "EFFICIENCY", "RELOCATE_BUILDING"]
    filled = _run(tmp_path, "objectmenu_special", paths, selected=110, output=30, efficiency=100, is_paused=False)
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert [c.path_id for c in find(tree, "BUILDING_CARDS").children] == ["POWER_PLANT"]
    assert [c.path_id for c in find(tree, "IMAGE_CARDS").children] == ["OFFSHORE_WINDPARK"]
    assert find(tree, "PRODUCED_ENERGY").props["TEXT"] == "30"
    assert find(tree, "EFFICIENCY").props["TEXT"] == "100%"
    assert find(tree, "STOPPRODUCTION").props["VISIBLE"] == "1"


def test_a_building_that_covers_shows_its_share_and_no_efficiency(tmp_path, monkeypatch):
    monkeypatch.setitem(specialcards2070.CARD_OF, 110, "fire_station")
    paths = [*HEAD, "OBJECT_BUTTON", "BUILDING_CARDS/FIRE_STATION", "DISASTER_TEXT"]
    paths += ["STOPPRODUCTION", "EFFICIENCY", "RELOCATE_BUILDING"]
    filled = _run(tmp_path, "objectmenu_special", paths, selected=110, output=50, is_paused=False)
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "DISASTER_TEXT").props["TEXT"] == "50%"
    assert find(filled.dialog, "EFFICIENCY").props["VISIBLE"] == "0"
    assert find(filled.dialog, "STOPPRODUCTION").props["VISIBLE"] == "1"
    assert find(filled.dialog, "STOPPRODUCTION").props["ICONGUID"] == "2600099"  # its action, not a pause


def test_a_station_of_ones_own_has_no_clean_up_button(tmp_path, monkeypatch):
    monkeypatch.setitem(specialcards2070.CARD_OF, 110, "ozone_maker")
    paths = [*HEAD, "OBJECT_BUTTON", "BUILDING_CARDS/OZONE_MAKER/CLEAN_UP_BUILDING", "OZONE_VALUE"]
    paths += ["STOPPRODUCTION", "EFFICIENCY", "RELOCATE_BUILDING"]
    filled = _run(tmp_path, "objectmenu_special", paths, selected=110, output=100, efficiency=100)
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "CLEAN_UP_BUILDING").props["VISIBLE"] == "0"
    assert find(filled.dialog, "OZONE_VALUE").props["TEXT"] == "+100"


def test_a_named_object_of_a_neutral_party_shows_that_name(tmp_path):
    paths = ["NAME", "LARGE_ACTION_BUTTON_BOX/NEUTRALBASE_SHIP_TRADE_LARGE", "CARGO_CARDS/CARGO_PANEL"]
    paths += ["CARGO_CARDS/BLOCKED_CARDLAYOUT", "TRADE_CARDS/TRADE_ITEMS", "TRADE_CARDS/TRADE_WARE_CARDS"]
    filled = _run(tmp_path, "objectmenu_neutral_base", paths, object_name="Fat Lady", menu_tab="ITEMS")
    assert not filled.missed, filled.missed
    assert find(filled.dialog, "NAME").props["TEXT"] == "Fat Lady"
    assert [c.path_id for c in find(filled.dialog, "CARGO_CARDS").children] == ["CARGO_PANEL"]
    assert [c.path_id for c in find(filled.dialog, "TRADE_CARDS").children] == ["TRADE_ITEMS"]


def test_a_building_without_a_card_keeps_the_dialog_and_says_so(tmp_path):
    filled = _run(tmp_path, "objectmenu_special", [*HEAD, "OBJECT_BUTTON", "BUILDING_CARDS"], selected=110)
    assert [i.value for i in filled.fills if i.window == "BUILDING_CARDS"] == [None]


def test_the_statistics_screen_shows_its_page_and_the_top_bar(tmp_path):
    paths = [
        "CURRENT_MONEY_VIEW",
        "CURRENT_PROFIT_VIEW",
        "CURRENT_LICENSES",
        "PAGES/OUTLINE_PAGE",
        "PAGES/BALANCE_PAGE",
    ]
    paths += ["TOP_BUTTONS/OUTLINE", "TOP_BUTTONS/BALANCE"]
    paths += [f"{name}_VALUE" for name in ("GAME_TIME", "CREDITS", "LICENCES", "GLOBAL_POPULATION")]
    filled = _run(
        tmp_path, "statistic_menu", paths,
        credits=23584, balance=1351, licenses=2016, population=8561, game_time="15:58:00", menu_tab="OUTLINE",
    )  # fmt: skip
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert [c.path_id for c in find(tree, "PAGES").children] == ["OUTLINE_PAGE"]
    assert find(tree, "TOP_BUTTONS/OUTLINE").props["FILLSTATE"] == "Checked"
    assert find(tree, "CURRENT_PROFIT_VIEW").props["TEXT"] == "<positivevalue>+1.351</positivevalue>"
    assert find(tree, "GAME_TIME_VALUE").props["TEXT"] == "15:58:00"
    assert find(tree, "GLOBAL_POPULATION_VALUE").props["TEXT"] == "8.561"


def test_diplomacy_picks_the_body_by_what_is_open_and_hides_the_war_lines_in_peace(tmp_path):
    paths = ["CURRENT_MONEY_VIEW", "CURRENT_PROFIT_VIEW", "CURRENT_LICENSES"]
    paths += ["BODY/BODY_MESSAGE", "BODY/BODY_PLAYERINFO", "BODY/BODY_PLAYERINFO_CSP"]
    paths += ["HEADER/CSP_HEADER", "HEADER/HUMAN_HEADER"] + [f"WAR_LINE{n}" for n in range(1, 9)]
    own = _run(tmp_path, "diplomacy_menu", paths, menu_tab="OWN", is_at_war=False)
    assert not own.missed, own.missed
    assert [c.path_id for c in find(own.dialog, "BODY").children] == ["BODY_PLAYERINFO"]
    assert [c.path_id for c in find(own.dialog, "HEADER").children] == ["HUMAN_HEADER"]
    assert find(own.dialog, "WAR_LINE8").props["VISIBLE"] == "0"
    party = _run(tmp_path, "diplomacy_menu", paths, menu_tab="PARTY")
    assert [c.path_id for c in find(party.dialog, "BODY").children] == ["BODY_PLAYERINFO_CSP"]
    assert (
        "VISIBLE" not in find(party.dialog, "WAR_LINE1").props
        or find(party.dialog, "WAR_LINE1").props["VISIBLE"] == "1"
    )


@pytest.mark.parametrize(
    ("points", "color"), [(3000, "20D224"), (1500, "20D224"), (1499, "F6D401"), (300, "F6D401"), (299, "F73939")]
)
def test_hit_points_take_the_color_of_their_share_of_the_maximum(tmp_path, points, color):
    plan = CFakeGame(tmp_path).plan()
    written = plan.hit_points(points, 3000)
    tag = f'<font color="{color}">'
    assert written == f"{tag}{plan.number(points)}</font>/{tag}3.000</font>"


def test_hit_points_without_the_color_texts_are_plain_numbers():
    plan = SPlanInput(SimpleNamespace(text=lambda _ident: ""), state_of({}))
    assert plan.hit_points(300, 300) == "300/300" and plan.hit_points(0, 0) == "0/0"


LAUNCHER = [*HEAD, "OBJECT_BUTTON", "LAUNCH", "ARM", "SELECT_TARGET", "INFO_PANEL_CARDS/IDLE_CARD"]
LAUNCHER += ["INFO_PANEL_CARDS/COOLDOWN_CARD/COOLDOWN_TEXT", "BACKGROUND_LIGHT"]
LAUNCHER += [f"INFO_PANEL_CARDS/IN_PROGRESS_CARD/PROGRESS_BOX/PROGRESS{n}" for n in range(1, 6)]
LAUNCHER += [f"IN_PROGRESS_CARD/TEXT_CARDS/{name}" for name in ("CHOOSE_TARGET_TEXT", "MISSILE_READY_TEXT", "ARM_TEXT")]


@pytest.mark.parametrize(
    ("stage", "card", "arm", "target", "launch"),
    [
        ("IDLE", "IDLE_CARD", "Normal", "Normal+Disabled", "Normal+Disabled"),
        ("BUILDING", "IN_PROGRESS_CARD", "Normal+Disabled", "Normal+Disabled", "Normal+Disabled"),
        ("TARGET", "IN_PROGRESS_CARD", "Checked", "Normal", "Normal+Disabled"),
        ("ARMED", "IN_PROGRESS_CARD", "Checked", "Checked", "Normal"),
        ("COOLING", "COOLDOWN_CARD", "Normal", "Normal+Disabled", "Normal+Disabled"),
    ],
)
def test_the_launcher_s_card_and_buttons_follow_its_stage(tmp_path, stage, card, arm, target, launch):
    state = {"selected": 110, "menu_tab": stage, "time_left": "29:58", "build_percent": 40}
    filled = _run(tmp_path, "objectmenu_missile_launcher", LAUNCHER, **state)
    assert not filled.missed, filled.missed
    tree = filled.dialog
    assert [c.path_id for c in find(tree, "INFO_PANEL_CARDS").children] == [card]
    states = [find(tree, name).props["FILLSTATE"] for name in ("ARM", "SELECT_TARGET", "LAUNCH")]
    assert states == [arm, target, launch]
    if stage == "BUILDING":
        assert find(tree, "ARM_TEXT").props["TEXT"] == "29:58"
        bars = [find(tree, f"PROGRESS{n}").props["CURRENTVALUE"] for n in range(1, 6)]
        assert bars == ["409600", "409600", "0", "0", "0"]  # 40 % of five bars, filled one after the other
        assert [c.path_id for c in find(tree, "TEXT_CARDS").children] == ["ARM_TEXT"]
    assert find(tree, "BACKGROUND_LIGHT").props["ALPHA"] == ("1" if stage == "ARMED" else "0")
    if stage == "COOLING":
        assert find(tree, "COOLDOWN_TEXT").props["TEXT"] == "29:58"


def test_an_unknown_launcher_stage_is_a_placeholder_and_a_raft_shows_its_name_alone(tmp_path):
    wrong = _run(tmp_path, "objectmenu_missile_launcher", LAUNCHER, selected=110, menu_tab="MAGIC")
    assert [i.value for i in wrong.fills if i.window == "INFO_PANEL_CARDS"] == [None]
    raft = _run(tmp_path, "objectmenu_flotsam", ["NAME", "OBJECT_BUTTON"], object_name="Raft")
    assert not raft.missed, raft.missed
    assert find(raft.dialog, "NAME").props["TEXT"] == "Raft"
    assert [i.value for i in _run(tmp_path, "objectmenu_flotsam", ["NAME"]).fills] == [None]


@pytest.mark.parametrize(("tab", "height"), [("ITEMS", "503"), ("TRADE", "503"), ("WARES", None)])
def test_the_warehouse_s_items_and_trade_tabs_keep_the_goods_card_s_height(tmp_path, tab, height):
    tree = _run(tmp_path, "objectmenu_warehouse", WAREHOUSE, selected=110, menu_tab=tab, can_trade=False).dialog
    assert find(tree, "MAIN_CARDS").props.get("EXTENT", {}).get("HEIGHT") == height


def test_a_free_slot_hides_every_bar_behind_its_last_deposit(tmp_path):
    rows = [f"CONTENT_BOX/RESOURCE_INFOBAR{n}" for n in range(1, 11)]
    paths = [*HEAD, "OBJECT_BUTTON", *rows]
    filled = _run(tmp_path, "objectmenu_resource", paths, selected=110, deposits=["Coal", "Iron"])
    assert not filled.missed, filled.missed
    assert [find(filled.dialog, row).props["VISIBLE"] for row in rows] == ["1", "1"] + ["0"] * 8
