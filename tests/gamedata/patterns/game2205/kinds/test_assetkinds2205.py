from annotoolbox.gamedata.patterns.game117 import pattern117
from annotoolbox.gamedata.patterns.game2205 import pattern2205


def test_the_stored_patterns_carry_the_installs_version_and_117s_format():
    pattern = pattern117.read_pattern("building-energy", pattern2205.PATTERN_DIR)
    assert pattern is not None and pattern["game_build"].endswith("data18")
    assert {
        "kind",
        "game_build",
        "assets",
        "selectors",
        "templates",
        "template_defaults",
        "components",
        "links",
    } <= set(pattern)
    assert {row["ref"] for row in pattern["links"]} <= set(pattern117.REFERENCED_BY.values())
    blocks = {row["name"] for row in pattern["components"]}
    assert {"Energy", "Factory", "Maintenance"} <= blocks  # the plants' own block beside the factory frame


def test_the_energy_plants_link_their_output_to_the_product_list():
    pattern = pattern117.read_pattern("building-energy", pattern2205.PATTERN_DIR)
    links = {row["path"]: row for row in pattern["links"]}
    assert links["Factory/Output/*/Type"]["targets"] == {"key:ProductType": links["Factory/Output/*/Type"]["count"]}
