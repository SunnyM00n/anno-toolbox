"""A laid text cut into runs of one look and placed (uicore/textruns), with a face of one width a character."""

from __future__ import annotations

import pytest

from annotoolbox.uicore import linebreak, textruns
from annotoolbox.uicore.textstyle import STextStyle

SIZED = linebreak.SSized(lambda text: len(text) * 10.0, 12.0, 9.0)
RULES = linebreak.SBreakRules("...", True, False, True, True, True, True, True)
BOLD, PLAIN = textruns.STextRun("cd e", is_bold=True), textruns.STextRun("ab ")


def test_a_line_is_cut_where_its_look_changes_and_keeps_its_place():
    runs = (PLAIN, BOLD, textruns.STextRun("f"))
    laid = linebreak.SLines(["ab cd", "ef"], 50.0, 27.0, 15.0, 12.0, 0.0, (0.0, 0.0))
    first, second = textruns.placed_lines(laid, "ab cd ef", 0, 80.0, SIZED)
    assert (first.start, second.start) == (0, 6) and second.y == pytest.approx(15.0)
    got = [(piece.text, piece.x, piece.run.is_bold) for piece in textruns.pieces(first, runs, SIZED)]
    assert got == [("ab ", 0.0, False), ("cd", 30.0, True)]
    assert [(p.text, p.run.is_bold) for p in textruns.pieces(second, runs, SIZED)] == [("e", True), ("f", False)]


def test_a_taller_picture_grows_its_line_and_the_text_stands_centred_in_it():
    picture = chr(linebreak.INLINE)
    runs = (textruns.STextRun(picture), textruns.STextRun(" x"))
    laid = linebreak.lay_out(f"{picture} x", STextStyle(size=10.0, inline=((20.0, 18.0),)), 0.0, 0.0, SIZED, RULES)
    (line,) = textruns.placed_lines(laid, f"{picture} x", 2, 100.0, SIZED, ((20.0, 18.0),))
    assert (line.x, line.height, line.text_y) == (pytest.approx(60.0), 18.0, 3.0)  # right-aligned: 100 - (20 + 20)
    first, rest = textruns.pieces(line, runs, SIZED, ((20.0, 18.0),))
    assert (first.picture, first.width, rest.text, rest.x) == (0, 20.0, " x", 20.0)


def test_a_cut_line_with_dots_is_found_in_the_text_it_was_cut_from():
    assert textruns.line_starts(["abc...", "xyz"], "abcdef xyz") == [0, 7]
    assert textruns.pieces(textruns.SPlacedLine("", 0.0, 0.0, 1.0, 0, 0.0), (), SIZED) == []
