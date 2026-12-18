"""``flashui/firechecks``: what is wrong with a movie itself, on synthetic movies and a fake install."""

from __future__ import annotations

import struct

from tests.fakes import FakeFiles
from tests.flashui.abcfakes import abc_file
from tests.flashui.flashuifakes import (
    TEXT,
    label_tag,
    one_frame_movie,
    place_bytes,
    show_tag,
    timeline_movie,
)
from tests.othergames.othergamesfakes import MOVIE, PNG_PATH, ui_files

from annotoolbox.flashui import firechecks
from annotoolbox.formats import feuread, feuwrite
from annotoolbox.formats.feuread import SExternalImage, STag
from annotoolbox.othergames import ui2205


def _messages(found) -> list[str]:
    return [finding.message for finding in found]


def _game_movie() -> feuread.SMovie:
    return feuread.read(ui_files()[MOVIE])


def test_a_movie_whose_pictures_and_fonts_the_install_has_checks_clean():
    ui = ui2205.CUiFiles(FakeFiles(ui_files()))
    movie = _game_movie()
    assert firechecks.picture_findings(movie, ui) == []
    assert firechecks.font_findings(movie) == [] and firechecks.label_findings(movie) == []


def test_a_picture_the_install_has_no_file_for_does_not_resolve():
    files = ui_files()
    del files[PNG_PATH]
    found = firechecks.picture_findings(_game_movie(), ui2205.CUiFiles(FakeFiles(files)))
    assert [finding.check for finding in found] == ["picture"] and "does not resolve" in found[0].message


def test_an_atlas_icon_no_table_lists_does_not_resolve_either():
    icon = SExternalImage(7, 2, 2, ".\\PNGs\\icons\\nowhere.png", 1, 0, ".\\PNGs\\icons\\nowhere.png")
    movie = one_frame_movie(STag(feuread.ATLAS_IMAGE, feuwrite.encode_image(icon, feuread.ATLAS_IMAGE)))
    found = firechecks.picture_findings(movie, ui2205.CUiFiles(FakeFiles(ui_files())))
    assert _messages(found) == [".\\PNGs\\icons\\nowhere.png does not resolve: the install has no file for it"]


def test_without_an_install_pictures_are_not_judged_and_a_huge_one_is_noted():
    huge = SExternalImage(7, 9000, 20, "big.png", 0, 0)
    movie = one_frame_movie(STag(feuread.IMAGE, feuwrite.encode_image(huge, feuread.IMAGE)))
    found = firechecks.picture_findings(movie, None)
    assert [(finding.check, "9000 x 20" in finding.message) for finding in found] == [("note", True)]


def test_a_text_that_names_a_font_the_movie_has_no_descriptor_for_is_found():
    lost = feuread.SEditText(9, TEXT.bounds, TEXT.flags, 77, None, 240, None, None, None, "", "Hi", b"")
    movie = one_frame_movie(STag(feuread.DEFINE_EDIT_TEXT, feuwrite.encode_edit_text(lost)))
    assert _messages(firechecks.font_findings(movie)) == ["text 9 names font 77, which the movie has no descriptor for"]


def test_a_label_two_frames_of_one_timeline_share_is_found_and_one_label_per_timeline_is_not():
    movie = timeline_movie(label_tag("up"), show_tag(), label_tag("down"), show_tag(), label_tag("up"), show_tag())
    assert _messages(firechecks.label_findings(movie)) == ["the stage: the label 'up' is on frames 1, 3"]
    sprite = STag(feuread.DEFINE_SPRITE, struct.pack("<HH", 2, 2),
                  children=[label_tag("a"), show_tag(), label_tag("a"), show_tag(), STag(feuread.END, b"")])  # fmt: skip
    again = timeline_movie(sprite, STag(feuread.PLACE_OBJECT2, place_bytes(2, 1)), label_tag("a"), show_tag())
    assert _messages(firechecks.label_findings(again)) == ["sprite 2: the label 'a' is on frames 1, 2"]


def _code_movie(code: bytes) -> feuread.SMovie:
    return timeline_movie(STag(feuread.DO_ABC, struct.pack("<I", 1) + b"\0" + code), show_tag())


def test_what_a_screen_reads_that_no_data_slot_carries_is_found():
    found = firechecks.data_findings(_code_movie(abc_file()))
    assert _messages(found) == ["Screen reads label, which no data slot of it or its base carries"]
    assert firechecks.data_findings(_code_movie(b"not byte code")) == []


def test_the_sources_checks_are_all_of_them_together():
    movie = _code_movie(abc_file())
    assert [finding.check for finding in firechecks.checks(movie, None, MOVIE)] == ["data"]
