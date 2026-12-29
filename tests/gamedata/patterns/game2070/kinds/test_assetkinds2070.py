from annotoolbox.gamedata.patterns.game117 import pattern117
from annotoolbox.gamedata.patterns.game2070 import pattern2070, patternkind2070


def test_no_kind_name_spells_harbour_the_2070_way():
    assert [kind.name for kind in patternkind2070.discover() if "harbour" in kind.name] == []  # 117's spelling


def test_the_stored_patterns_name_blocks_and_links_in_the_format_of_117s_sheet():
    pattern = pattern117.read_pattern("building-factory", pattern2070.PATTERN_DIR)
    assert pattern is not None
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
    assert pattern["templates"] == {"FactoryBuilding": pattern["assets"]}
    assert {row["ref"] for row in pattern["links"]} <= set(pattern117.REFERENCED_BY.values())
