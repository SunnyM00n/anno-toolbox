"""117's infotip definitions as the preview reads them: tips with their elements, texts and nesting, and what a missing
or damaged file gives."""

from __future__ import annotations

import struct

import pytest
from tests.uiengine.infotipfakes import FakeTipFiles, FakeTipTree, element, tip_file

from annotoolbox.formats import filedb
from annotoolbox.uiengine import infotipdefs


@pytest.fixture(autouse=True)
def _fresh():
    infotipdefs.reset()
    yield
    infotipdefs.reset()


def test_a_tip_reads_its_elements_with_their_texts_ids_and_nesting():
    data = tip_file({
        7: [element("Headline", text_id=1000000000111),
            element("Container", children=(element("TextValue", text="Capacity", value="{Static.Size}"),)),
            element("Template", template=9)],
        9: [element("Paragraph", text="Plain")],
    })  # fmt: skip
    found = infotipdefs.read(data)
    headline, container, template = found[7].elements
    assert (headline.kind, headline.text_id, headline.text) == ("Headline", 1000000000111, "")
    inner = container.children[0]
    assert (inner.kind, inner.text, inner.value) == ("TextValue", "Capacity", "{Static.Size}")
    assert (template.kind, template.template) == ("Template", 9)
    assert found[9].elements[0].text == "Plain"


def test_an_element_kind_the_table_lacks_is_no_known_kind_and_not_the_root():
    unknown = filedb.STag("InfoElement", [filedb.SAttrib("ElementType", struct.pack("<I", 99))])
    (found,) = infotipdefs.read(tip_file({1: [unknown]}))[1].elements
    assert found.kind == ""


def test_a_number_cut_short_raises_the_readers_own_error():
    short = filedb.STag("InfoElement", [filedb.SAttrib("ElementType", b"\x02\x00")])
    with pytest.raises(infotipdefs.CInfotipError, match="uint32"):
        infotipdefs.read(tip_file({1: [short]}))


@pytest.mark.parametrize("data", [b"", b"not a file", bytes(40)])
def test_a_file_that_is_no_infotip_document_raises_the_readers_own_error(data):
    with pytest.raises(infotipdefs.CInfotipError):
        infotipdefs.read(data)


def test_a_truncated_document_raises_the_readers_own_error():
    data = tip_file({1: [element("Paragraph", text="x" * 50)]})
    with pytest.raises(infotipdefs.CInfotipError):
        infotipdefs.read(data[: len(data) // 2])


def test_the_games_definitions_are_read_once_and_kept():
    tree = FakeTipTree({infotipdefs.PATH: tip_file({5: [element("Paragraph", text="a")]})})
    files = FakeTipFiles(tree)
    first = infotipdefs.definitions(files)
    tree.m_files[infotipdefs.PATH] = b""  # a second read would fail
    assert infotipdefs.definitions(files) is first and 5 in first


def test_a_game_without_the_file_or_with_a_damaged_one_has_no_definitions():
    assert infotipdefs.definitions(FakeTipFiles(FakeTipTree({}))) == {}
    assert infotipdefs.definitions(FakeTipFiles(FakeTipTree({infotipdefs.PATH: b"junk"}))) == {}
