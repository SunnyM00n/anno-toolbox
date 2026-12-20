"""``uicore/linebreak``: the break and cut rules over a face of fixed advances; the rules are what the game's text
probe showed (docs/ui/117/layout.md "Labels")."""

from __future__ import annotations

import pytest

from annotoolbox.uicore import linebreak
from annotoolbox.uicore.textstyle import EAlign, STextStyle, aligned_offset

FIXED = linebreak.SSized(lambda text: 10.0 * len(text), 20.0, 15.0)  # 10 a character, a line 20 high
# the rules the mechanism is tested with: what was measured on 117 (``uiengine.measured.text``), not proof of the game's
RULES = linebreak.SBreakRules("...", True, False, True, True, True, True, True)


def test_an_estimated_face_gives_no_room_to_the_undrawn_marks():
    face = linebreak.estimate(10.0)
    assert face.advance(f"ab{linebreak.ZERO_WIDTH_SPACE}{linebreak.SOFT_HYPHEN}") == pytest.approx(10.0)
    assert (face.first, face.ascent) == pytest.approx((12.5, 10.0))


def test_a_zero_width_space_takes_no_room_and_a_cjk_line_breaks_at_it():
    zws = linebreak.ZERO_WIDTH_SPACE
    narrow = linebreak.SSized(lambda text: 10.0 * sum(c not in linebreak.UNDRAWN for c in text), 20.0, 15.0)
    style = STextStyle(size=16.0, is_wrapping=True)
    assert linebreak.lay_out(f"大型{zws}仓库", style, 100.0, 0.0, narrow, RULES).lines == [f"大型{zws}仓库"]  # it fits
    wrapped = linebreak.lay_out(f"大型{zws}仓库{zws}建筑", style, 45.0, 0.0, narrow, RULES)
    assert [line.replace(zws, "") for line in wrapped.lines] == ["大型仓库", "建筑"] and wrapped.width_px == 40.0


def test_a_wrapped_lines_trailing_blanks_take_no_room():
    """A wrapped text that ends in a blank: its last line is as wide as its words (a label the running game showed
    reports 571.9 for a line 575.8 wide with its blank); a text on one line keeps its blank (4 labels)."""
    style = STextStyle(size=16.0, leading=1.25, is_wrapping=True)
    wrapped = linebreak.lay_out("aaa bbb ", style, 75.0, 0.0, FIXED, RULES)
    assert wrapped.lines == ["aaa bbb"] and wrapped.width_px == 70.0
    assert linebreak.lay_out("aaa bbb ", STextStyle(), 75.0, 0.0, FIXED, RULES).width_px == 80.0  # one line keeps it


def test_a_paragraphs_leading_blank_takes_room():
    """A label the running game showed that starts with a blank (and ends in one) is wider by the leading blank only."""
    style = STextStyle(size=16.0, leading=1.25, is_wrapping=True)
    laid = linebreak.lay_out(" aaa bbb ", style, 100.0, 0.0, FIXED, RULES)
    assert laid.lines == [" aaa bbb"] and laid.width_px == 80.0
    assert linebreak.lay_out("aaa bbb ccc", style, 75.0, 0.0, FIXED, RULES).lines == [
        "aaa bbb",
        "ccc",
    ]  # not after a break
    assert linebreak.line_width(f"a{chr(linebreak.INLINE)}", FIXED, ((30.0, 40.0),)) == 40.0


def test_the_overflow_modes_cut_and_size_as_the_game_does():
    wrapped = linebreak.lay_out(
        "aaa bbb ccc", STextStyle(size=16.0, leading=1.25, is_wrapping=True), 75.0, 0.0, FIXED, RULES
    )
    assert wrapped.lines == ["aaa bbb", "ccc"] and (wrapped.width_px, wrapped.height_px) == (70.0, 40.0)
    ellipsis = STextStyle(cut="ellipsis", is_clipping=True)
    assert linebreak.lay_out("abcdefghij", ellipsis, 60.0, 0.0, FIXED, RULES).lines == ["abc..."]  # three full stops
    assert linebreak.lay_out("ab cdefgh", ellipsis, 60.0, 0.0, FIXED, RULES).lines == ["ab..."]  # the blank goes
    clipped = linebreak.lay_out("abcdefghij", STextStyle(is_clipping=True), 60.0, 0.0, FIXED, RULES)
    assert clipped.lines == ["abcdefghij"] and clipped.width_px == 60.0  # ClipPixel: as wide as the plane
    by_character = linebreak.lay_out(
        "abcdefghij", STextStyle(is_clipping=True, cut="character"), 65.0, 0.0, FIXED, RULES
    )
    assert by_character.lines == ["abcdef"] and by_character.width_px == 65.0
    justified = STextStyle(size=16.0, leading=1.25, is_wrapping=True, align=3)
    assert linebreak.lay_out("aaa bbb ccc", justified, 75.0, 0.0, FIXED, RULES).width_px == 75.0
    assert linebreak.lay_out("aaa", justified, 75.0, 0.0, FIXED, RULES).width_px == 30.0  # one line stays as it is


def test_the_vertical_overflow_keeps_the_whole_lines_that_fit():
    style = STextStyle(size=16.0, leading=1.25, is_wrapping=True, vcut="line")
    kept = linebreak.lay_out("aaa bbb ccc ddd eee", style, 75.0, 45.0, FIXED, RULES)
    assert kept.lines == ["aaa bbb", "ccc ddd"] and kept.height_px == 40.0
    style.vcut = "ellipsis"
    assert linebreak.lay_out("aaa bbb ccc ddd eee", style, 75.0, 45.0, FIXED, RULES).lines == ["aaa bbb", "ccc..."]


def test_a_picture_taller_than_its_line_is_centred_on_it_and_counts_whole():
    style = STextStyle(size=16.0, leading=1.25, inline=((30.0, 40.0),))
    text = chr(linebreak.INLINE) + "ab"
    laid = linebreak.lay_out(text, style, 0.0, 0.0, FIXED, RULES)
    assert laid.lines == [text] and (laid.width_px, laid.height_px, laid.rise) == (50.0, 40.0, 10.0)
    style.inline = (None,)  # a picture of unknown size: a square of the line [I]
    assert linebreak.lay_out(text, style, 0.0, 0.0, FIXED, RULES).width_px == 40.0


def _budgeted(budget: int) -> linebreak.SSized:
    """``FIXED`` that gives up once more than ``budget`` characters have been measured."""
    left = [budget]

    def advance(text: str) -> float:
        left[0] -= len(text)
        assert left[0] >= 0, "the cut measures the text over and over"
        return 10.0 * len(text)

    return linebreak.SSized(advance, 20.0, 15.0)


def test_a_long_unbroken_text_is_cut_without_measuring_it_again_for_every_character():
    word = "a" * 4000
    laid = linebreak.lay_out(word, STextStyle(is_wrapping=True), 100.0, 0.0, _budgeted(200_000), RULES)
    assert laid.lines == ["a" * 10] * 400
    for style, expected in ((STextStyle(cut="character"), "a" * 10), (STextStyle(cut="ellipsis"), "a" * 7 + "...")):
        assert linebreak.lay_out(word, style, 100.0, 0.0, _budgeted(40_000), RULES).lines == [expected]


@pytest.mark.parametrize("text", ["abcdefghij", "ab cdefgh   ", "  abc  defghijklm n", "a" * 23 + "  "])
@pytest.mark.parametrize("width", [5.0, 25.0, 40.0, 100.0])
def test_the_cuts_are_the_longest_that_fit_as_one_character_at_a_time_finds_them(text, width):
    def longest(line: str, fits) -> str:
        while len(line) > 1 and not fits(line):
            line = line[:-1]
        return line

    cut = linebreak.lay_out(text, STextStyle(cut="character"), width, 0.0, FIXED, RULES).lines[0]
    assert cut == longest(text, lambda line: 10.0 * len(line) <= width)
    dotted = linebreak.lay_out(text, STextStyle(cut="ellipsis"), width, 0.0, FIXED, RULES).lines[0]
    if 10.0 * len(text) > width:
        head = text
        while head and 10.0 * len(head.rstrip() + "...") > width:
            head = head[:-1]
        assert dotted == head.rstrip() + "..."
    wrapped = linebreak.lay_out(text, STextStyle(is_wrapping=True), width, 0.0, FIXED, RULES).lines
    assert "".join(wrapped).replace(" ", "") == text.replace(" ", "")
    assert all(len(line) == 1 or 10.0 * len(line) <= width for line in wrapped)


def test_the_two_cuts_work_over_any_advance():
    def advance(text: str) -> float:
        return 10.0 * len(text)

    assert linebreak.split_word("abcdefg", advance, 30.0, RULES) == ["abc", "def", "g"]
    assert linebreak.split_word("", advance, 30.0, RULES) == [""] and linebreak.split_word(
        "ab", advance, 0.0, RULES
    ) == ["a", "b"]
    assert linebreak.cut_line("abcdefg", advance, 50.0, False, RULES) == "abcde"
    assert linebreak.cut_line("abcdefg", advance, 50.0, True, RULES) == "ab..."
    assert linebreak.cut_line("abcdefg", advance, 10.0, True, RULES) == RULES.ellipsis  # the dots stand alone
    assert linebreak.cut_line("ab", advance, 90.0, True, RULES, is_forced=True) == "ab..."


def test_an_alignment_takes_its_share_of_the_free_room():
    got = [aligned_offset(10.0, align) for align in EAlign]
    assert got == [0.0, 5.0, 10.0, 0.0] and aligned_offset(-4.0, EAlign.CENTER) == -2.0


@pytest.mark.parametrize("width", [0.0, 5.0])
def test_an_empty_text_and_a_plane_narrower_than_a_character_give_lines(width):
    assert linebreak.lay_out("", STextStyle(is_wrapping=True), width, 0.0, FIXED, RULES).lines == [""]
    assert linebreak.lay_out("ab", STextStyle(is_wrapping=True, cut="ellipsis"), width, 0.0, FIXED, RULES).lines
