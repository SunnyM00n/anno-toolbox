"""2070's cards of the special building menu (``objectmenu_special.dlg``): which card each special building shows.

``CARD_OF`` maps 2070's GUID to a card's key, ``CARD_BY_KEY`` the key to its dialog node, picture and number. Start there.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SCard:
    """A card of the special menu: its index, the dialog node it stands in, its picture, what its number shows."""

    key: str
    index: int
    group: str  # the node of ``BUILDING_CARDS`` the card is in; a card with several pictures names one of them
    picture: str  # the .bkg of the picture, below ``objectmenu_frames/special_buildings_menus/``
    value: str | None = None  # "electricity" (produced), "eco" (the effect) or None


CARDS = (
    SCard("ozone_maker", 1, "OZONE_MAKER", "special_ozone_maker_img.bkg", "eco"),
    SCard("police_station", 2, "POLICE_STATION", "special_police_station_img.bkg"),
    SCard("hospital", 3, "HOSPITAL", "special_hospital_img.bkg"),
    SCard("tree_planter", 4, "TREE_PLANTER", "special_planter_img.bkg"),
    SCard("fire_station", 5, "FIRE_STATION", "special_fire_station_img.bkg"),
    SCard("monitoring_station", 6, "MONITORING_STATION", "special_monitoring_station_img.bkg", "eco"),
    SCard("harbour_turret", 7, "MILITARY_TURRET", "special_harbor_defense_turret_img.bkg"),
    SCard("advanced_turret", 8, "MILITARY_TURRET", "special_advanced_defense_turret_techs_img.bkg"),
    SCard("anti_aircraft", 9, "MILITARY_TURRET", "special_anti_aircraft_img.bkg"),
    SCard("underwater_defence", 10, "MILITARY_TURRET", "special_underwater_defense_img.bkg"),
    SCard("final_storage", 11, "ECO_BUILDING", "special_final_storage_img.bkg", "eco"),
    SCard("waste_incinerator", 12, "ECO_BUILDING", "special_waste_incinerator_img.bkg", "eco"),
    SCard("river_filter_plant", 13, "ECO_BUILDING", "special_river_filter_plant_img.bkg", "eco"),
    SCard("weather_control_base", 14, "ECO_BUILDING", "special_weather_control_base_img.bkg", "eco"),
    SCard("deacidification_station", 15, "ECO_BUILDING", "special_deadification_img.bkg", "eco"),
    SCard("former_balance_ecos", 16, "ECO_BUILDING", "special_former_ecos_img.bkg", "eco"),
    SCard("former_balance_techs", 17, "ECO_BUILDING", "special_former_techs_img.bkg", "eco"),
    SCard("hydroelectric", 18, "POWER_PLANT", "special_hydroelectric_power_plant_img.bkg", "electricity"),
    SCard("wind_park", 19, "POWER_PLANT", "special_wind_park_img.bkg", "electricity"),
    SCard("cogeneration", 20, "POWER_PLANT", "special_cogeneration_power_plant_img.bkg", "electricity"),
    SCard("solar_tower", 21, "POWER_PLANT", "special_solar_tower_img.bkg", "electricity"),
    SCard("sea_current_turbine", 22, "POWER_PLANT", "special_sea_current_turbine_img.bkg", "electricity"),
    SCard("offshore_wind_park", 23, "POWER_PLANT", "special_offshore_wind_park_img.bkg", "electricity"),
    SCard("geothermic", 24, "POWER_PLANT", "geothermic_plant.bkg", "electricity"),
    SCard("repair_dock", 25, "REPAIR_DOCK", "special_repair_crane_img.bkg"),
    SCard("shield_generator", 26, "SHIELD_GENERATOR", "special_shield_generator_img.bkg"),
)
CARD_BY_KEY = {card.key: card for card in CARDS}

# 2070's GUID of each building a card stands for (the names are in the key); the coal and nuclear plants have the
# production menu with the electricity in place of a product (class POWER), the three stations the channel menu
CARD_OF = {
    10061: "ozone_maker",  # ozone_maker_base
    10205: "ozone_maker",  # ozone_maker_green_offensive
    10129: "police_station",
    10128: "hospital",
    10027: "tree_planter",  # treefarm
    10130: "fire_station",
    10192: "monitoring_station",
    10101: "harbour_turret",  # harbour_defence_turret
    10124: "advanced_turret",  # advanced_defence_turret
    10099: "anti_aircraft",  # anti_aircraft_site
    10125: "underwater_defence",  # underwater_defence_battery
    40000108: "underwater_defence",  # defence_platform
    10169: "final_storage",
    10170: "waste_incinerator",
    10123: "river_filter_plant",
    10193: "weather_control_base",
    10267: "deacidification_station",
    7102006: "former_balance_ecos",
    7102007: "former_balance_techs",
    10087: "hydroelectric",  # hydroelectric_powerplant
    10029: "wind_park",
    10173: "cogeneration",  # cogeneration_power_station
    10070: "solar_tower",
    10010: "sea_current_turbine",
    10082: "offshore_wind_park",
    40000004: "geothermic",  # geothermical_powerplant
    40000116: "geothermic",  # the same plant of the Aquanauts
    10132: "repair_dock",
    10089: "shield_generator",  # mobile_shield_generator
}
