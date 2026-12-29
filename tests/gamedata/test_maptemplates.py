"""The map template record (``.a7tinfo``): read, edited and written back byte for byte, with no window and no editor."""

from __future__ import annotations

import struct

import pytest
from tests.mapedit.mapeditfakes import ISLAND, ints_bytes, start, template_bytes
from tests.mapedit.mapeditfakes import slot_tag as slot

from annotoolbox.formats import filedb
from annotoolbox.formats.filedb import SAttrib, STag
from annotoolbox.gamedata import maptemplates as template
from annotoolbox.gamedata.maptemplates import KIND_FIXED, KIND_SLOT, KIND_START


@pytest.mark.parametrize("version", [1, 2, 3])
def test_a_template_reads_and_writes_back_byte_for_byte(version):
    raw = template_bytes(version)
    t = template.read(raw)
    assert t.size == (2048, 2048) and t.playable == (20, 20, 2020, 2020)
    kinds = [(e.kind, e.x, e.z, e.size) for e in t.elements]
    assert kinds == [
        (KIND_FIXED, 800, 800, 0),
        (KIND_SLOT, 200, 200, 1),
        (KIND_SLOT, 1200, 300, 0),
        (KIND_START, 600, 1500, 0),
    ]
    assert t.elements[0].MapFilePath == ISLAND and t.elements[0].IslandLabel == "isle"
    assert t.render() == raw


@pytest.mark.parametrize("version", [1, 3])
def test_edits_change_only_what_was_edited(version):
    t = template.read(template_bytes(version))
    t.elements[1].x, t.elements[1].size, t.elements[2].type = 264, 0, 4
    t.elements[0].Rotation90 = 3
    del t.elements[3]
    t.elements.append(template.new_element(KIND_START, 999, 1001))
    t.elements.append(template.new_element(KIND_SLOT, 1000, 1000, size=2, type=1))
    back = template.read(t.render())
    assert [(e.kind, e.x, e.z, e.size, e.type) for e in back.elements] == [
        (KIND_FIXED, 800, 800, 0, 0),
        (KIND_SLOT, 264, 200, 0, 0),
        (KIND_SLOT, 1200, 300, 0, 4),
        (KIND_START, 1000, 1000, 0, 0),
        (KIND_SLOT, 1000, 1000, 2, 1),
    ]
    assert back.elements[0].Rotation90 == 3
    assert struct.unpack("<I", back.root.find("ElementCount").data)[0] == 5
    assert back.elements[1].tag.path("Element/Size") is None  # Small is written as no Size, as vanilla does


def test_a_new_element_of_a_kind_the_template_lacks_takes_the_vanilla_shape():
    t = template.read(template_bytes(elements=[slot(100, 100)]))
    t.elements.append(template.new_element(KIND_FIXED, 400, 400, MapFilePath=ISLAND, Rotation90=1, IslandLabel="new"))
    t.elements.append(template.new_element(KIND_START, 50, 50))
    back = template.read(t.render())
    assert (back.elements[1].MapFilePath, back.elements[1].Rotation90, back.elements[1].IslandLabel) == (
        ISLAND,
        1,
        "new",
    )
    assert back.elements[2].kind == KIND_START


def test_a_template_without_a_playable_area_reads_and_writes_back():
    mt = STag(
        "MapTemplate",
        [SAttrib("Size", ints_bytes(512, 512)), SAttrib("ElementCount", struct.pack("<I", 1)), start(8, 8)],
    )
    raw = filedb.write(STag("", [mt]))
    t = template.read(raw)
    assert t.playable == (0, 0, 512, 512) and t.render() == raw


def test_a_file_without_a_map_template_is_refused_with_a_value_error():
    with pytest.raises(ValueError, match="not a map template"):
        template.read(filedb.write(STag("", [STag("Other", [])])))
    with pytest.raises(ValueError):
        template.read(b"")
    with pytest.raises(ValueError):
        template.read(template_bytes()[:40])


def test_positions_snap_to_the_vanilla_grid():
    assert template.snap(13) == 16 and template.snap(11) == 8 and template.snap(-3) == 0
    assert template.new_element(KIND_SLOT, 13, 11).x == 16


def test_an_island_label_with_an_umlaut_keeps_its_letters_and_an_ascii_one_its_bytes():
    umlaut, plain = "Nord-Insel Süd", "N_CORE1"
    t = template.read(template_bytes(elements=[slot(100, 100)]))
    t.elements.append(template.new_element(KIND_FIXED, 400, 400, MapFilePath=ISLAND, IslandLabel=umlaut))
    t.elements.append(template.new_element(KIND_FIXED, 500, 500, MapFilePath=ISLAND, IslandLabel=plain))
    raw = t.render()
    back = template.read(raw)
    assert (back.elements[1].IslandLabel, back.elements[2].IslandLabel) == (umlaut, plain)
    assert (
        umlaut.encode("utf-8") in raw and plain.encode("ascii") in raw
    )  # the narrow string's code page is a guess [I]
