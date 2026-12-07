"""The info bar's fill plan: money, island, fertilities, raw materials, goods slots and the open sea."""

from __future__ import annotations

from tests.guiold.guioldfakes import CFakeGame, dialog, find, values

from annotoolbox.guiold.fillplans import registry
from annotoolbox.guiold.values import ESource


def _bar() -> str:
    paths = [
        "CURRENT_MONEY_VIEW",
        "CURRENT_PROFIT_VIEW",
        "CURRENT_ECO_MANPOWER",
        "CURRENT_RESIDENTS_VIEW",
        "ECO_MANPOWER_SUMMARY_PANEL/BUILDCOSTS",
        "MONEY_SUMMARY_PANEL/BUILDCOSTS",
        "RESOURCES_PANEL",
        "ISLAND_INFO/ISLAND_NAME",
        "ISLAND_INFO/SHOW_RESOURCES_BUTTON",
        "ISLAND_INFO/RESOURCE_RESIZE_PANEL/RESOURCES_BOXLAYOUT/NO_RESOURCES_LABEL",
        "WARES_PANEL_BG/WARES_BOX",
        "ENERGY_PANEL/ENERGY_VALUE/VALUE",
        "ECOBALANCE_PANEL/ECOBALANCE_VALUE/VALUE",
    ]
    paths += [f"FERTILITIES_LIST/FERTILITY_{n}" for n in range(1, 5)]
    for n in range(10):
        paths += [f"RESOURCE_PANEL{n}/RESOURCE{n}/{part}" for part in ("RESOURCE_ICON", "RESOURCE_AMOUNT")]
    for n in range(1, 8):
        panel = f"WARES_PANEL{n}"
        paths += [
            f"{panel}/BUILDCOSTS",
            f"{panel}/DROPZONE",
            f"{panel}/WARES_VALUE/VALUE",
            f"{panel}/WARES_VALUE/WARE_ICON",
        ]
    paths.append("WARES_PANEL1/BUILDCOSTS_COOP")
    return dialog(paths)


def _run(tmp_path, **state):
    game = CFakeGame(tmp_path)
    filled = registry.fill(game.m_files, "infobar", game.parse(_bar()), game.plan(**state))
    assert not filled.missed, filled.missed
    return filled


def test_an_island_in_view(tmp_path):
    filled = _run(
        tmp_path,
        credits=77991,
        balance=-36,
        has_island=True,
        city_name="Haven",
        fertilities=["Soy"],
        resources=["Oil", "Basalt"],
        goods_slots=["Tools"],
        stock={"Tools": 1234},
        energy=14,
    )
    tree = filled.dialog
    assert find(tree, "CURRENT_MONEY_VIEW").props["TEXT"] == "77.991"
    assert find(tree, "CURRENT_PROFIT_VIEW").props["TEXT"] == "<negativevalue>-36</negativevalue>"
    assert find(tree, "ISLAND_NAME").props["TEXT"] == "Haven"
    assert find(tree, "FERTILITY_1").props["ICONGUID"] == "600"
    assert find(tree, "FERTILITY_2").props["VISIBLE"] == "0"
    assert find(tree, "RESOURCE0/RESOURCE_ICON").props["ICONGUID"] == "701"  # ResourceOrder: Basalt first
    assert find(tree, "RESOURCE_PANEL2").props["VISIBLE"] == "0"
    assert find(tree, "RESOURCE_RESIZE_PANEL").props["EXTENT"]["WIDTH"] == "0"  # the strip is closed
    assert find(tree, "WARES_PANEL_BG").props["EXTENT"]["LEFT"] == "175"  # the closed strip leaves no gap
    assert find(tree, "WARES_PANEL1/WARES_VALUE/WARE_ICON").props["ICONGUID"] == "500"
    assert find(tree, "WARES_PANEL1/WARES_VALUE/VALUE").props["TEXT"] == "1.234"
    assert find(tree, "WARES_PANEL2").props["VISIBLE"] == "1"  # slots 1 and 2 always show
    assert find(tree, "WARES_PANEL3").props["VISIBLE"] == "0"
    assert find(tree, "MONEY_SUMMARY_PANEL/BUILDCOSTS").props["VISIBLE"] == "0"


def test_the_open_sea_closes_the_bar(tmp_path):
    tree = _run(tmp_path, has_island=False).dialog
    assert find(tree, "ISLAND_INFO").props["VISIBLE"] == "0"
    assert find(tree, "RESOURCES_PANEL").templates == ["INFOBAR_RESOURCE_PANEL_TEMPLATE_EMPTY"]


def test_what_no_state_gives_keeps_the_stored_value_and_is_marked(tmp_path):
    filled = _run(tmp_path)
    assert "TEXT" not in find(filled.dialog, "CURRENT_MONEY_VIEW").props
    assert values(filled.fills, "CURRENT_MONEY_VIEW", "TEXT") == [None]
    assert filled.counts()[ESource.PLACEHOLDER.name] >= 5
