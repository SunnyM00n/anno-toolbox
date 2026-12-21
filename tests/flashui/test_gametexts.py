"""What a UI movie takes from the game (``flashui.gametexts``): the text ids and data fields it names, only those
read, kept for the installed build, and what a missing file or entry gives."""

from __future__ import annotations

import pytest
from tests.fakes import FakeFiles
from tests.flashui.abcfakes import abc_file
from tests.flashui.flashuifakes import movie_bytes, texts_movie
from tests.flashui.gametextfakes import CONTROLLER, OTHER, SCREEN, game_files

from annotoolbox.flashui import gametexts
from annotoolbox.flashui.gametexts import DATA, DEFAULT_LINE, LINE, TOOLTIP, CGameTexts, SDataField, SLineUse
from annotoolbox.flashui.gametexts import SCREEN as BY_SCREEN
from annotoolbox.formats import feuread
from annotoolbox.othergames import texts2205, ui2205


def store_of(files: dict[str, bytes], cache=None, stamp: str = "build 1") -> CGameTexts:
    return CGameTexts(ui2205.CUiFiles(FakeFiles(files)), cache, stamp, m_controller=CONTROLLER)


def test_a_movie_names_its_three_texts_and_two_data_fields_and_only_those_are_read():
    store = store_of(game_files())
    found = store.load(SCREEN, "english")
    assert found.needs.lines == (
        SLineUse("1001", LINE, "Screen", "btn", 6),
        SLineUse("1002", DEFAULT_LINE, "Screen", "btn", 6),
        SLineUse("1003", TOOLTIP, "Screen", "btn", 6),
    )
    assert found.fields == (
        SDataField("label", BY_SCREEN, owner="Screen"),
        SDataField("Title", DATA, "String", "'Title'", "ScreenFrameBase"),
    )
    assert set(found.texts) == {"1001", "1002", "1003", "2000"}  # the three, and the one 1001 inserts
    assert found.missing == () and found.source == {}
    table = store.m_table
    assert (table.m_file_reads, table.m_entries_read) == (1, 4)  # never the entries 999 and 3000
    assert store.m_analysed == 2  # the movie and the controller's; no other movie


def test_a_second_open_reads_no_movie_and_a_second_run_reads_no_file(tmp_path):
    files = game_files()
    store = store_of(files, tmp_path)
    first = store.load(SCREEN, "english")
    analysed, reads = store.m_analysed, store.m_table.m_file_reads
    assert store.load(SCREEN, "english") == first
    assert (store.m_analysed, store.m_table.m_file_reads) == (analysed, reads)  # the cache answers
    again = store_of(dict.fromkeys(files, b"not read again"), tmp_path)  # the next run: all from the kept folder
    assert again.load(SCREEN, "english") == first
    assert (again.m_analysed, again.m_table.m_file_reads) == (0, 0)
    updated = store_of(files, tmp_path, "build 2")  # a game update: everything is read anew
    assert updated.load(SCREEN, "english") == first and updated.m_analysed == 2


def test_a_kept_index_of_another_shape_is_read_anew(tmp_path):
    (tmp_path / "movie-texts.json").write_text(
        '{"format": 1, "stamp": "build 1", "movies": {"data/ui/screen.feu": [["1"]]}, "screens": {}}', "utf-8"
    )
    store = store_of(game_files(), tmp_path)
    assert store.load(SCREEN, "english").needs.keys() == ("1001", "1002", "1003") and store.m_analysed == 2


def test_another_language_brings_the_english_texts_to_check_against_and_says_what_it_lacks():
    found = store_of(game_files()).load(SCREEN, "german")
    assert found.texts["1001"].startswith("Spiele") and found.source["1001"].startswith("Play")
    assert found.missing == ("1003",) and "1003" in found.source  # the German file has no entry 1003


def test_a_missing_text_file_is_an_error_and_a_movie_without_code_names_nothing():
    store = store_of(game_files(has_german=False))
    with pytest.raises(texts2205.CTexts2205Error, match="german"):
        store.load(SCREEN, "german")
    plain = store_of(game_files() | {SCREEN: movie_bytes(), gametexts.RELEASE: b""})
    found = plain.load(SCREEN, "english")  # its code block does not read, and no controller's movie
    assert found.needs.lines == () and found.fields == () and found.texts == {}
    with pytest.raises(feuread.CFeuError):
        store_of(game_files() | {SCREEN: b"no movie"}).load(SCREEN, "english")


def test_an_install_without_the_controllers_movie_or_table_has_no_data_fields():
    files = game_files()
    del files[gametexts.RELEASE]
    assert store_of(files).load(SCREEN, "english").fields == ()
    other_name = CGameTexts(ui2205.CUiFiles(FakeFiles(game_files())))  # the game's controller name: not this fake's
    assert other_name.load(SCREEN, "english").fields == ()


def test_the_movie_as_the_editor_has_it_is_read_and_not_kept(tmp_path):
    store = store_of(game_files(), tmp_path)
    edited = feuread.read(texts_movie(abc_file()))  # the edit file replaced it by one that names no text
    assert store.load(SCREEN, "english", edited).needs.lines == ()
    assert store.load(SCREEN, "english").needs.keys() == ("1001", "1002", "1003")  # the game's own is kept


def test_who_else_names_a_text_is_known_once_every_movie_was_looked_through(tmp_path):
    files = game_files()
    store, said = store_of(files, tmp_path), []
    store.load(SCREEN, "english")
    assert store.users("1001") is None and not store.is_indexed()  # not yet: it would be half an answer
    read = store.index_users(lambda done, count: said.append((done, count)))
    assert read == len(ui2205.CUiFiles(FakeFiles(files)).movies()) - 1 and said[-1] == (read, read)
    assert store.users("1001") == sorted([OTHER, SCREEN, gametexts.RELEASE]) and store.users("999") == []
    assert store.index_users() == 0
    kept = store_of(files, tmp_path)
    assert kept.is_indexed() and kept.users("1003") == store.users("1003") and kept.m_analysed == 0


def test_a_movie_that_does_not_read_names_nothing_in_the_index():
    store = store_of(game_files() | {"data/ui/broken.feu": b"no movie"})
    store.index_users()
    assert store.is_indexed() and SCREEN in store.users("1001")


def test_a_text_is_filled_as_far_as_the_files_go_and_drawn_raw_with_its_placeholders_marked():
    texts = store_of(game_files()).load(SCREEN, "english")
    filled = gametexts.stage_lines(texts, texts.texts.get)
    assert set(filled.by_instance) == {(6, "btn")}  # the default text and the tooltip are not on the stage
    line = filled.by_instance[(6, "btn")]
    assert (line.key, line.text, line.marks) == ("1001", "Play Arctic & win 12 credits", ())
    raw = gametexts.stage_lines(texts, texts.texts.get, is_raw=True).by_instance[(6, "btn")]
    assert raw.text == "Play [GUIDNAME 2000] & win [AMOUNT] credits" and raw.marks == ((5, 20), (27, 35))
    assert gametexts.stage_lines(texts, lambda _key: None).by_instance == {}  # no text: the field keeps its own


def test_an_inserted_text_is_followed_but_not_in_a_circle_and_markup_is_not_drawn():
    table = {"1": "a [GUIDNAME 2]", "2": "b [GUIDNAME 1]"}
    assert gametexts.filled("[GUIDNAME 1]", table.get) == "a b a Name"  # three insertions deep, then a sample
    assert gametexts.filled("[GUIDNAME 9] [GUIDNAME x]", table.get) == "Name Name"  # no such entry, no number
    assert gametexts.plain("A <b>bold</b><br />tip <font color='#f00'>x</font> 3 < 5") == "A bold\ntip x 3 < 5"
