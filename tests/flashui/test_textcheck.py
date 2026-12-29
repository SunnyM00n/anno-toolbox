"""flashui.textcheck: the game-text tools' logic with no window."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.flashui import gametexts, textcheck
from annotoolbox.othergames.installs import GAMES


def _texts(**extra):
    base = {
        "language": "german",
        "texts": {"a": "Hello  there\nfriend", "b": "x"},
        "path": "m/one.feu",
        "needs": SimpleNamespace(
            lines=[
                SimpleNamespace(key="a", kind=gametexts.LINE, owner="m::One", instance="Title"),
                SimpleNamespace(key="zz", kind=gametexts.TOOLTIP, owner="m::One", instance="Tip"),
            ]  # fmt: skip
        ),
        "fields": [
            SimpleNamespace(name="n", kind=gametexts.DATA, type_name="int", default="7", default_id="b", owner="m::O")
        ],
    }
    return SimpleNamespace(**(base | extra))


def test_titles_and_one_line_texts():
    assert (
        textcheck.one_line("a  b\nc") == "a b c"
        and len(textcheck.one_line("x" * 500)) == textcheck.LIST_TEXT_CHARACTERS
    )


def test_the_project_line_wins_over_the_game_text_and_none_is_none():
    texts = _texts()
    assert textcheck.shown(texts, {"german": {"a": "mine"}}, "a") == "mine"
    assert textcheck.shown(texts, {}, "a").startswith("Hello") and textcheck.shown(texts, {}, "nope") is None
    assert textcheck.shown(None, {}, "a") is None


def test_why_not_names_the_missing_piece():
    game = next(iter(GAMES))
    other = next(key for key in GAMES if key != game)
    assert textcheck.why_not(game, False, True, None) and textcheck.why_not(game, True, False, None)
    assert textcheck.why_not(game, True, True, None)
    assert textcheck.why_not(game, True, True, SimpleNamespace(defined=False, game=game))
    wrong = textcheck.why_not(game, True, True, SimpleNamespace(defined=True, game=other))
    assert GAMES[other].name in wrong
    assert textcheck.why_not(game, True, True, SimpleNamespace(defined=True, game=game)) == ""


def test_the_used_note_counts_the_other_movies():
    named = SimpleNamespace(named_by=lambda language, key: ["x"] * 2)
    users = [f"m/{n}.feu" for n in range(9)] + ["m/one.feu"]
    store = SimpleNamespace(users=lambda key: users, m_table=named)
    note = textcheck.used_note(store, _texts(), "a")
    assert "(+3)" in note and "0.feu" in note and "5.feu" in note and "6.feu" not in note and "one.feu" not in note
    pending = SimpleNamespace(users=lambda key: None, m_table=SimpleNamespace(named_by=lambda *a: []))
    assert textcheck.used_note(pending, _texts(), "a") and textcheck.used_note(None, _texts(), "a") == ""


def test_the_lists_show_the_text_or_that_it_is_missing_and_the_default_with_its_text():
    rows = textcheck.line_rows(_texts(), {})
    assert rows[0].cells[0] == "a" and rows[0].cells[3] == "Hello there friend" and rows[0].picks == "a"
    assert rows[1].picks == "" and rows[1].cells[2] == "One.Tip"
    assert textcheck.field_rows(_texts())[0].cells[3] == "7  (x)"
    assert textcheck.line_rows(None, {}) == [] and textcheck.field_rows(None) == []
