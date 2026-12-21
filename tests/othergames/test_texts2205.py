"""Anno 2205's text files read on demand (``othergames.texts2205``): only the wanted entries, the file kept for the
installed build, and what a missing or damaged file gives."""

from __future__ import annotations

import pytest
from tests.fakes import FakeFiles
from tests.flashui.gametextfakes import ENGLISH, game_files, text_file

from annotoolbox.gamedata import texttags
from annotoolbox.othergames import texts2205, ui2205
from annotoolbox.othergames.texts2205 import CTexts2205Error, CTextTable2205

ENGLISH_PATH = texts2205.TEXTS.format(language="english")


def table_of(files: dict[str, bytes], cache=None, stamp: str = "build 1") -> CTextTable2205:
    return CTextTable2205(ui2205.CUiFiles(FakeFiles(files)), cache, stamp)


def test_only_the_wanted_entries_are_read_and_an_id_without_an_entry_is_left_out():
    table = table_of(game_files())
    assert table.languages() == ["english", "german"]
    found = table.texts("english", ["1001", "1003", "77"])
    assert found == {"1001": "Play [GUIDNAME 2000] & win [AMOUNT] credits", "1003": "A <b>bold</b> tip"}
    assert (table.m_file_reads, table.m_entries_read) == (1, 2)
    assert table.texts("german", [1003, 2000]) == {"2000": "Arktis"}  # the language has no 1003
    assert table.texts("english", ["2000"]) == {"2000": "Arctic"} and table.m_file_reads == 2  # one read a language


def test_an_entry_is_decoded_as_the_game_shows_it():
    files = {ENGLISH_PATH: text_file({"1": "a&#8230;b &#x41; &amp;amp; &unknown; x\r\ny", "2": "", "1 ": "again"})}
    files[ENGLISH_PATH] += b"<Text><GUID>3</GUID><Text /></Text><Text><GUID>1</GUID><Text>second</Text></Text>"
    found = table_of(files).texts("english", ["1", "2", "3"])
    assert found == {"1": "a…b A &amp; &unknown; x\ny", "2": "", "3": ""}  # the first entry of an id counts


def test_the_entries_that_insert_a_text_are_known():
    table = table_of(game_files())
    assert table.named_by("english", "2000") == ("1001",) and table.named_by("english", "1001") == ("3000",)
    assert table.named_by("english", "999") == ()


def test_a_second_table_reads_the_kept_copy_not_the_install(tmp_path):
    files = game_files()
    first = table_of(files, tmp_path)
    assert first.texts("english", ["1002"]) == {"1002": "Default"} and first.m_file_reads == 1
    files[ENGLISH_PATH] = b"gone: the kept copy answers"
    second = table_of(files, tmp_path)
    assert second.texts("english", ["1002", "2000"]) == {"1002": "Default", "2000": "Arctic"}
    assert second.m_file_reads == 0 and second.named_by("english", "2000") == ("1001",)


def test_another_build_or_a_damaged_copy_reads_the_install_again(tmp_path):
    files = game_files()
    table_of(files, tmp_path).texts("english", ["1002"])
    updated = table_of(files | {ENGLISH_PATH: text_file(ENGLISH | {"1002": "New default"})}, tmp_path, "build 2")
    assert updated.texts("english", ["1002"]) == {"1002": "New default"} and updated.m_file_reads == 1
    (tmp_path / "texts_english.xml").write_bytes(b"cut short")
    again = table_of(files, tmp_path, "build 2")
    assert again.texts("english", ["1002"]) == {"1002": "Default"} and again.m_file_reads == 1
    (tmp_path / "texts_english.index.json").write_text('{"format": 1, "stamp": "build 2", "spans": 5}', "utf-8")
    assert table_of(files, tmp_path, "build 2").texts("english", ["2000"]) == {"2000": "Arctic"}


def test_a_missing_or_empty_text_file_says_which(tmp_path):
    table = table_of(game_files(has_german=False), tmp_path)
    assert table.languages() == ["english"]
    with pytest.raises(CTexts2205Error, match="no text file for german"):
        table.texts("german", ["1001"])
    with pytest.raises(CTexts2205Error, match="texts_english.xml: the file holds no text entries"):
        table_of({ENGLISH_PATH: b"<TextExport></TextExport>"}).texts("english", ["1"])
    assert not list(tmp_path.iterdir())  # nothing is kept of a file that did not read


def test_a_kept_copy_that_cannot_be_read_is_an_error_of_the_texts(tmp_path):
    files = game_files()
    table = table_of(files, tmp_path)
    table.texts("english", ["1002"])
    (tmp_path / "texts_english.xml").unlink()
    with pytest.raises(CTexts2205Error, match="cannot be read"):
        table.texts("english", ["1002"])


def test_the_text_tags_come_from_the_data_set_file_and_a_file_without_them_checks_nothing():
    tags = table_of(game_files()).tags()
    assert tags.names == {"GUIDNAME": 'The name of an "asset"', "AMOUNT": "", "GUI_COLOR": ""}
    assert tags.colors == ("Red",) and tags.arguments == {"GUI_COLOR": frozenset({"Red"})}
    assert tags.known == frozenset({"GUIDNAME", "AMOUNT", "GUI_COLOR"})
    none = table_of({}).tags()
    assert none == texttags.STextTags() and none.known is None and none.arguments == {}
    assert texttags.read(b"\xff\xfe not a data set file").known is None
