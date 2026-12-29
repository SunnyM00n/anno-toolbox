"""uiengine.layers: the library's and the game's files, and the parent chain."""

from annotoolbox.uiengine import layers
from annotoolbox.uiengine.library import CLibrary, SItem


def _library() -> CLibrary:
    return CLibrary([SItem("Component", "aa", "Base"), SItem("Component", "bb", "Child", parent="aa")])


def test_layer_of():
    library = _library()
    assert layers.layer_of("AA", library) == layers.LIBRARY
    assert layers.layer_of("zz", library) == layers.GAME


def test_a_guid_without_a_file_in_117_is_1800s_when_1800_ships_it_else_unknown():
    library, has_file = _library(), {"g1"}.__contains__
    assert layers.layer_of("g1", library, has_file) == layers.GAME
    assert layers.layer_of("t1", library, has_file, {"t1"}.__contains__) == layers.GAME_1800
    assert layers.layer_of("t2", library, has_file, {"t1"}.__contains__) == layers.UNKNOWN
    assert layers.layer_of("t2", library, has_file) == layers.UNKNOWN
    assert layers.layer_of("aa", library, has_file) == layers.LIBRARY  # the library's line comes first
    assert {layers.GAME_1800, layers.UNKNOWN} <= set(layers.LAYER_NAMES)


def test_parent_chain_marks_a_parent_without_a_file():
    chain = layers.parent_chain("g1", _library(), {"g1": "t1"}.get, {"g1"}.__contains__, {"t1"}.__contains__)
    assert chain == [("g1", layers.GAME), ("t1", layers.GAME_1800)]


def test_parent_chain_crosses_layers():
    chain = layers.parent_chain("g1", _library(), {"g1": "bb"}.get)
    assert chain == [("g1", layers.GAME), ("bb", layers.LIBRARY), ("aa", layers.LIBRARY)]


def test_parent_chain_ends_on_a_cycle():
    chain = layers.parent_chain("g1", _library(), {"g1": "g2", "g2": "g1"}.get)
    assert [g for g, _ in chain] == ["g1", "g2"]
