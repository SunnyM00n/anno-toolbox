from pathlib import Path
from types import SimpleNamespace

import pytest

from annotoolbox.formats import filedb
from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117 import patternkind117
from annotoolbox.gamedata.patterns.game117.kinds import world


def _context(tmp_path: Path) -> patternkind117.SContext:
    assets = SimpleNamespace(maindata=tmp_path / "maindata")
    return patternkind117.SContext(assets, {}, "build")  # type: ignore[arg-type]


def _document() -> filedb.STag:
    path = filedb.SAttrib("MaterialSetFileName", "data/base/set.xml".encode("utf-16-le"))
    props = filedb.STag("FileNames", [filedb.SAttrib("#7", "data/base/props/tree.cfg".encode("utf-16-le"))])
    deep = filedb.STag("A", [filedb.STag("B", [filedb.STag("C", [filedb.STag("D")])])])
    return filedb.STag("Root", [filedb.STag("Terrain", [path]), filedb.STag("PropGrid", [props]), deep])


def test_a_document_record_lists_sections_to_the_depth_and_the_files_its_text_names():
    record = world.document_record("gamedata", 3, "x.a7m", _document())
    assert record.guid == 3 and record.name == "x.a7m"
    assert record.components == ("Terrain", "PropGrid", "PropGrid/FileNames", "A", "A/B", "A/B/C")
    assert record.links == (("PropGrid/FileNames/#", "file:.cfg"), ("Terrain/MaterialSetFileName", "file:.xml"))


def test_a_document_that_could_not_be_read_is_a_record_with_nothing():
    record = world.document_record("a7minfo", 1, "broken.a7minfo", None)
    assert record.components == () and record.links == ()


def test_text_of_reads_short_ascii_and_utf16_and_nothing_else():
    assert world._text_of(b"data/base/a.cfg") == "data/base/a.cfg"
    assert world._text_of("data/base/a.cfg".encode("utf-16-le")) == "data/base/a.cfg"
    assert world._text_of(b"\x01\x02\x03\x04\x05\x06\x07\x08\x09") is None
    assert world._text_of(b"short") is None
    assert world._text_of(b"a" * 500) is None


def test_a_text_record_lists_the_level_file_tags_and_survives_bad_xml():
    record = world.text_record("a7te", 1, "t.a7te", "<Level><Dimensions><X>1</X></Dimensions><Scenario/></Level>")
    assert record.components == ("Level/Dimensions", "Level/Dimensions/X", "Level/Scenario")
    assert world.text_record("a7te", 2, "bad.a7te", "<Level><").components == ()
    assert world.text_record("a7te", 3, "none.a7te", None).components == ()


def test_a_file_that_cannot_be_read_raises(tmp_path, monkeypatch):
    class _Files:
        def __init__(self, *_):
            pass

        def iter_paths(self, prefix, suffix):
            return ["data/base/provinces/islands/a/a.a7minfo"]

        def read(self, path):
            return b"junk"

    monkeypatch.setattr(world, "CAnno117Files", _Files)
    with pytest.raises(patterndata.CPatternError, match="cannot be read"):
        world.read_files(
            _context(tmp_path), world.SFileKind("x", ".a7minfo", "a7minfo", world.plain_document, "/islands/")
        )


def test_a_file_reader_keeps_only_files_under_its_folder(tmp_path, monkeypatch):
    class _Files:
        def __init__(self, *_):
            pass

        def iter_paths(self, prefix, suffix):
            return ["data/base/provinces/x/islands/a/a.a7te", "data/base/provinces/x/templates/b/b.a7te"]

        def read(self, path):
            return b"<Level><Size/></Level>"

    monkeypatch.setattr(world, "CAnno117Files", _Files)
    records = world.read_files(
        _context(tmp_path), world.SFileKind("x", ".a7te", "a7te", world.text_document, "/islands/")
    )
    assert [record.name for record in records] == ["data/base/provinces/x/islands/a/a.a7te"]


def test_every_file_kind_has_a_kind_that_reads_it_and_a_reader_that_names_its_template():
    kinds = {kind.name: kind for kind in world.KINDS}
    for name, file_kind in world.FILE_KINDS.items():
        assert (
            kinds[name].records is not None and not kinds[name].selectors and file_kind.summary == kinds[name].summary
        )
