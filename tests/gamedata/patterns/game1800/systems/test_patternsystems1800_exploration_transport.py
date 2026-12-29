import pytest

from annotoolbox.gamedata.patterns.game1800 import patternsystem1800

SYSTEMS = {
    "expeditions": {"Expedition", "ExpeditionDecision", "ExpeditionOption", "ExpeditionEvent", "ExpeditionFeature"},
    "newspaper": {"NewspaperArticle", "NewspaperBalancing", "NewsArticleList", "IncidentNewsTracker"},
    "research-centre": {"ResearchFeature", "ResearchSubcategory", "Godlike", "ResearchCenter", "ItemWithUICrafting"},
    "items-by-building": {"GuildhouseItem", "TownhallItem", "CultureItem", "HarborOfficeItem", "VehicleItem"},
    "harbors": {"HarborWarehouse7", "DocklandMain", "Shipyard", "VisitorPier", "HarborDepot"},
    "airships": {"AirShip", "WarAirShip", "AirshipPlatform", "AirshipPostFreeModule"},
    "railway-and-buses": {"RailwayFeature", "Busstop", "PublicServiceBuildingWithBus"},
}
TAGS = {  # the blocks that make each system what it is, and that the stored file must have found
    "expeditions": {"ExpeditionAttribute", "OptionAttribute", "BaseMorale"},
    "newspaper": {"NewsTrackerBase", "NewsPriority", "NewspaperUpgrade"},
    "research-centre": {"CraftableItem", "CraftingCosts", "ChanceForGodlikePercent"},
    "items-by-building": {"ItemEffect", "ItemAction", "CultureUpgrade", "PierUpgrade", "ShipyardUpgrade"},
    "harbors": {"LoadingPier", "Dockland", "DistributionCenter", "KontorUpgrade"},
    "airships": {"Bombarder", "ItemReplacer", "MetaItemStorageAccess"},
    "railway-and-buses": {"TrainStation", "IsRailway", "BusActivation", "IsBusNeed"},
}


@pytest.mark.parametrize("name", sorted(SYSTEMS))
def test_a_system_is_stored_and_finds_its_assets_and_its_blocks_in_the_install(name):
    stored = patternsystem1800.read(name)
    assert stored is not None and stored["system"] == name
    templates = {row["template"] for row in stored["features"] + stored["ui_features"]}
    assert SYSTEMS[name] <= templates
    found = {row["tag"]: row["assets"] for row in stored["participants"]}
    assert TAGS[name] <= set(found) and all(found[tag] > 0 for tag in TAGS[name])


def test_a_template_is_the_own_asset_of_one_system_of_these_only():
    seen: dict[str, str] = {}
    for name in SYSTEMS:
        stored = patternsystem1800.read(name)
        for row in stored["features"]:
            assert seen.setdefault(row["template"], name) == name, row["template"]
