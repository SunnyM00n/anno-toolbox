"""The core's placeholders of a game's texts (``gamedata.texts.texttokens``): every form found, two texts compared, the
unknown and the broken ones flagged, a text filled for a preview, a range widened to whole tokens."""

from __future__ import annotations

import pytest

from annotoolbox.gamedata.texts import texttokens
from annotoolbox.gamedata.texts.texttokens import EXTRA, MALFORMED, MISSING, UNKNOWN, SIssue

KNOWN = {"GUIDNAME", "AMOUNT", "GUI_COLOR", "KEYBINDING", "TIME_LEFT"}


@pytest.mark.parametrize(
    ("text", "name", "argument", "form"),
    [
        ("[AMOUNT]", "AMOUNT", "", texttokens.BRACKET),  # a tag alone
        ("[GUIDNAME 1001]", "GUIDNAME", "1001", texttokens.BRACKET),  # with a number
        ("[GUI_COLOR Red]", "GUI_COLOR", "Red", texttokens.BRACKET),  # with a word
        ("[KEYBINDING Rotate(left)]", "KEYBINDING", "Rotate(left)", texttokens.BRACKET),  # with a call
        ("{Text:GetText(5)}", "", "Text:GetText(5)", texttokens.BRACE),  # an expression
        ("{a{b}c}", "", "a{b}c", texttokens.BRACE),  # nested: one token
    ],
)
def test_each_form_of_a_placeholder_is_one_token(text, name, argument, form):
    (token,) = texttokens.tokens(f"before {text} after")
    assert (token.text, token.name, token.argument, token.form) == (text, name, argument, form)
    assert (token.start, token.end) == (7, 7 + len(text))


def test_tokens_come_in_reading_order_and_a_tag_inside_an_expression_is_not_one_of_its_own():
    text = "[A] and {x [B]} then [C 1]"
    assert texttokens.placeholders(text) == ["[A]", "{x [B]}", "[C 1]"]
    assert texttokens.spans(text) == ((0, 3), (8, 15), (21, 26))
    assert texttokens.placeholders("plain, a [ alone and 5 > 3") == []


def test_a_translation_holds_the_same_set_in_any_order():
    source = "[A] of [B], [A] more"
    assert texttokens.compare(source, "[B]: [A] und [A]") == ([], [])
    assert texttokens.compare(source, "[B]: [A]") == (["[A]"], [])  # one of the two is gone
    assert texttokens.compare(source, "[A] [A] [B] [C]") == ([], ["[C]"])
    assert texttokens.issues(source, "nur [B]") == [SIssue(MISSING, "[A]"), SIssue(MISSING, "[A]")]


def test_a_dropped_an_added_an_unknown_and_a_broken_placeholder_are_each_an_issue():
    source = "Win [AMOUNT] in [TIME_LEFT]"
    assert texttokens.issues(source, "Gewinne [AMOUNT] in [TIME_LEFT]", KNOWN) == []
    assert texttokens.issues(source, "Gewinne in [TIME_LEFT]", KNOWN) == [SIssue(MISSING, "[AMOUNT]")]
    found = texttokens.issues(source, source + " [AMOUNTT]", KNOWN)
    assert found == [SIssue(EXTRA, "[AMOUNTT]"), SIssue(UNKNOWN, "[AMOUNTT]")]
    assert SIssue(MALFORMED, "[TIME_LEFT") in texttokens.issues(source, "Win [AMOUNT] in [TIME_LEFT", KNOWN)
    assert SIssue(MALFORMED, "[]") in texttokens.issues("a", "a []")
    assert texttokens.issues("a", "a {") == [SIssue(MALFORMED, "{")]
    assert texttokens.issues("a", "a }") == [SIssue(MALFORMED, "}")]


def test_what_the_games_own_text_holds_is_never_unknown_or_broken_and_no_list_checks_no_names():
    odd = "The [OLD_TAG] and an open [TIME_LEFT"
    assert texttokens.issues(odd, odd, KNOWN) == []  # the game ships it so
    assert texttokens.issues("a", "a [ANYTHING]") == [SIssue(EXTRA, "[ANYTHING]")]  # no list: not unknown
    assert texttokens.unknown("[GUI_COLOR Red] [GUI_COLOR Rde]", KNOWN, {"GUI_COLOR": {"Red"}}) == ["[GUI_COLOR Rde]"]
    assert texttokens.unknown("[1] {x}", KNOWN) == []  # no tag name: not judged


def test_a_preview_fills_what_is_resolved_and_shows_a_sample_by_name_for_the_rest():
    text = "[GUIDNAME 7]: [AMOUNT] in [TIME_LEFT], [SHARE_PERCENT] by [KEYBINDING x] [OWNER_NAME] [ODD_ONE] {f()}"
    resolve = lambda token: "Arctic" if token.text == "[GUIDNAME 7]" else None  # noqa: E731
    assert texttokens.fill(text, resolve) == "Arctic: 12 in 1:30, 50% by Key Name odd one …"
    assert texttokens.fill("no tokens") == "no tokens" and texttokens.fill("[GUIDNAME 7]") == "Name"


def test_a_range_is_widened_to_whole_tokens_and_a_place_inside_one_is_found():
    text = "ab [TAG x] cd"
    assert texttokens.whole(text, 5, 6) == (3, 10)  # inside the token
    assert texttokens.whole(text, 1, 4) == (1, 10) and texttokens.whole(text, 9, 12) == (3, 12)  # cutting an edge
    assert texttokens.whole(text, 0, 3) == (0, 3) and texttokens.whole(text, 3, 10) == (3, 10)  # beside, exactly
    assert texttokens.inside(text, 4).text == "[TAG x]"
    assert texttokens.inside(text, 3) is None and texttokens.inside(text, 10) is None  # at its edges: outside


def test_places_are_counted_as_the_text_box_counts_them():
    text = "a\U0001f600[T]"  # a character beyond the basic plane is two units in the box
    assert texttokens.utf16_index(text, 2) == 3 and texttokens.text_index(text, 3) == 2
    assert texttokens.utf16_index("abc", 2) == 2 and texttokens.text_index("abc", 2) == 2
    assert texttokens.text_index(text, 99) == len(text)
