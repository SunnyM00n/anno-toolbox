"""The viewer's model facts: the 117 conventions an .rdm breaks, and the elements a model's material reads that its mesh lacks."""

from __future__ import annotations

from tests import rdmfiles

from annotoolbox.viewer import dataview, modelfacts

CONFIG = (
    "<Config><ConfigType>MODEL</ConfigType><VertexFormat>{layout}</VertexFormat>"
    "<FileName>data/m/house.rdm</FileName></Config>"
)


def _read(data: bytes | None):
    return lambda name: data if name == "data/m/house.rdm" else None


def test_a_file_that_is_not_an_rdm_is_one_unreadable_problem():
    assert modelfacts.convention_problems(b"not a model")[0].startswith("unreadable:")


def test_an_rdm_with_a_layout_117_does_not_ship_is_listed():
    problems = modelfacts.convention_problems(rdmfiles.static_file())
    assert any("is not a layout of 117's own files" in problem for problem in problems)


def test_a_layout_the_mesh_holds_in_full_lacks_nothing():
    text = CONFIG.format(layout="P4h_N4b_G4b_B4b_T2h")
    assert modelfacts.lacking_elements(text, _read(rdmfiles.one_mesh_file())) == []


def test_a_layout_with_an_element_the_mesh_lacks_names_it():
    text = CONFIG.format(layout="P4h_N4b_G4b_B4b_T2h_I4b_W4b")
    found = modelfacts.lacking_elements(text, _read(rdmfiles.one_mesh_file()))
    assert [(lack.rdm, lack.lacking) for lack in found] == [("data/m/house.rdm", ("I4b", "W4b"))]


def test_a_mesh_that_is_missing_or_unreadable_is_not_reported_as_lacking():
    text = CONFIG.format(layout="P4h_N4b_G4b_B4b_T2h_I4b_W4b")
    assert modelfacts.lacking_elements(text, _read(None)) == []
    assert modelfacts.lacking_elements(text, _read(b"junk")) == []


def test_the_problems_open_the_rdm_only_when_asked_for_117():
    data = rdmfiles.static_file()
    assert dataview.problems_of("a/house.rdm", data) is None
    assert dataview.problems_of("a/house.rdm", data, check_117=True)


def test_a_config_lists_the_lack_in_words_and_a_clean_one_says_so():
    text = CONFIG.format(layout="P4h_N4b_G4b_B4b_T2h_I4b").encode()
    lines = dataview.problems_of("a/house.cfg", text, _read(rdmfiles.one_mesh_file()))
    assert lines is not None and "I4b" in lines[0] and "draws nothing" in lines[0]
    block = dataview.problem_block(lines)
    assert block.startswith("1 problem\n") and block.endswith("\n\n")
    assert dataview.problem_block([]).startswith("No problems found.")
    assert dataview.problem_block(None) == ""


def test_a_config_without_a_reader_has_no_list():
    assert dataview.problems_of("a/house.cfg", b"<x/>") is None


def test_an_rdm_is_shown_as_a_model():
    assert dataview.display_kind("a/house.rdm", rdmfiles.static_file()) == "model"
