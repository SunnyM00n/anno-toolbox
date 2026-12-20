"""Text entry in Play mode (``textentry``): typing, the caret and the selection, the characters a field's flags take, and
the values the typed text gives the widget (docs/apps/ui-editor.md "Play mode")."""

from __future__ import annotations

from annotoolbox.uiengine import textentry as t


def _rules(**flags):
    held = {
        "maximum": t.MAX_COUNT, "multiline": t.MULTILINE, "password": t.PASSWORD, "numeric": t.NUMERIC,
        "negative": t.NEGATIVE, "time": t.TIME_ONLY, "filename": t.FILENAME, "brackets": t.BRACKETS,
        "keep": t.KEEP_FOCUS, "lost": t.ACCEPT_ON_LOST, "select": t.SELECT_ON_FOCUS, "clipboard": t.CLIPBOARD,
    }  # fmt: skip
    values = {held[name]: value for name, value in flags.items()}
    return t.rules(False, lambda uid, default: values.get(uid, default))


def test_typing_puts_the_text_at_the_caret_and_moves_it_on():
    edit, is_refused = t.insert(t.SEdit("ac", 1), _rules(), "b")
    assert edit == t.SEdit("abc", 2) and not is_refused
    assert t.insert(edit, _rules(), "XY")[0] == t.SEdit("abXYc", 4)


def test_typing_over_a_selection_replaces_it():
    edit = t.SEdit("hello", 5, 0)
    assert t.insert(edit, _rules(), "J")[0] == t.SEdit("J", 1)
    assert t.selected(edit) == "hello"


def test_backspace_and_delete_take_one_character_or_the_selection():
    edit = t.SEdit("abc", 1)
    assert t.erase(edit, False) == t.SEdit("bc", 0)
    assert t.erase(edit, True) == t.SEdit("ac", 1)
    assert t.erase(t.SEdit("abc", 0), False) == t.SEdit("abc", 0)  # nothing before the caret
    assert t.erase(t.SEdit("abc", 3, 1), False) == t.SEdit("a", 1)


def test_the_caret_moves_and_shift_grows_a_selection_from_where_it_began():
    edit = t.SEdit("abc", 1)
    assert t.move(edit, "Right", False) == t.SEdit("abc", 2)
    assert t.move(edit, "Home", False) == t.SEdit("abc", 0)
    assert t.move(edit, "End", False) == t.SEdit("abc", 3)
    grown = t.move(t.move(edit, "Right", True), "Right", True)
    assert grown == t.SEdit("abc", 3, 1) and t.selected(grown) == "bc"
    assert t.move(grown, "Left", False) == t.SEdit("abc", 1)  # a plain arrow ends it at its edge
    assert t.move(t.SEdit("abc", 0), "Left", False) == t.SEdit("abc", 0)


def test_home_and_end_go_to_the_ends_of_the_line_and_with_ctrl_of_the_whole_text():
    edit = t.SEdit("ab\ncde\nf", 5)
    assert t.move(edit, "Home", False) == t.SEdit(edit.text, 3)
    assert t.move(edit, "End", False) == t.SEdit(edit.text, 6)
    assert t.move(edit, "Home", False, True) == t.SEdit(edit.text, 0)
    assert t.move(edit, "End", False, True) == t.SEdit(edit.text, 8)


def test_up_and_down_move_a_line_at_the_same_column_and_stay_on_the_first_and_last_line():
    edit = t.SEdit("abcd\nx\nefgh", 3)
    down = t.move_line(edit, False, False)
    assert down == t.SEdit(edit.text, 6)  # the short line's end
    assert t.move_line(down, False, False) == t.SEdit(edit.text, 8)  # column 1 of the last line
    assert t.move_line(t.SEdit(edit.text, 10), False, False) == t.SEdit(edit.text, 10)
    assert t.move_line(edit, True, False) == edit
    assert t.move_line(down, True, True) == t.SEdit(edit.text, 1, 6)  # Shift selects from where the caret was


def test_a_search_boxs_up_and_down_choose_an_entry_and_both_go_to_the_previous_one_as_read():
    assert t.pick(None, 3, "Up") == 2 and t.pick(None, 3, "Down") == 0
    assert t.pick(2, 3, "Up") == 1 and t.pick(0, 3, "Up") == 2  # the previous one, wrapping
    assert t.pick(2, 3, "Down") == 1 and t.pick(0, 3, "Down") == 2  # the quirk: Down goes back too
    assert t.pick(None, 0, "Up") is None and t.pick(1, 0, "Down") is None


def test_ctrl_arrows_jump_over_the_letters_and_digits_next_to_the_caret_and_not_over_a_blank():
    edit = t.SEdit("ab12 cd", 5)
    assert t.jump(edit, False, False) == t.SEdit("ab12 cd", 5)  # a blank stands before it: it does not move
    assert t.jump(t.SEdit("ab12 cd", 3), False, False) == t.SEdit("ab12 cd", 0)
    assert t.jump(t.SEdit("ab12 cd", 0), True, False) == t.SEdit("ab12 cd", 4)
    grown = t.jump(t.SEdit("ab12 cd", 5), True, True)
    assert grown == t.SEdit("ab12 cd", 7, 5) and t.selected(grown) == "cd"


def test_ctrl_backspace_cuts_at_the_start_of_the_word_and_drops_what_follows_the_caret():
    assert t.cut_word(t.SEdit("one two three", 7)) == t.SEdit("one ", 4)
    assert t.cut_word(t.SEdit("one ", 4)) == t.SEdit("one ", 4)


def test_the_overwrite_mode_replaces_the_character_at_the_caret_unless_it_is_at_the_end():
    assert t.insert(t.SEdit("abc", 1), _rules(), "X", True)[0] == t.SEdit("aXc", 2)
    assert t.insert(t.SEdit("abc", 3), _rules(), "X", True)[0] == t.SEdit("abcX", 4)
    assert t.insert(t.SEdit("abc", 1), _rules(), "X", False)[0] == t.SEdit("aXbc", 2)
    assert t.insert(t.SEdit("abc", 3, 1), _rules(), "X", True)[0] == t.SEdit("aX", 2)  # a selection is replaced whole


def test_a_search_boxes_delete_button_empties_its_text():
    assert t.cleared() == {(t.SEARCH_TEXT,): "", (t.DELETE_VISIBLE,): False}


def test_select_all_selects_the_text_and_a_field_that_selects_on_focus_starts_so():
    assert t.select_all(t.SEdit("abc", 1)) == t.SEdit("abc", 3, 0)
    assert t.select_all(t.SEdit("", 0)) == t.SEdit("", 0)
    assert t.begin("abc", _rules(select=True)) == t.SEdit("abc", 3, 0)
    assert t.begin("abc", _rules()) == t.SEdit("abc", 3)


def test_the_maximum_character_count_cuts_what_is_typed():
    edit, is_refused = t.insert(t.SEdit("ab", 2), _rules(maximum=4), "cdef")
    assert edit.text == "abcd" and is_refused
    assert t.insert(t.SEdit("abcd", 4), _rules(maximum=4), "x") == (t.SEdit("abcd", 4), True)
    assert t.insert(t.SEdit("abcd", 4, 0), _rules(maximum=4), "xy")[0].text == "xy"  # the selection makes room
    assert t.insert(t.SEdit("abcd", 4), _rules(maximum=0), "efgh")[0].text == "abcdefgh"  # 0: unlimited


def test_a_numeric_field_takes_digits_and_a_leading_minus_only_where_negatives_are_allowed():
    assert t.insert(t.SEdit(), _rules(numeric=True), "a1b2")[0].text == "12"
    assert t.insert(t.SEdit(), _rules(numeric=True), "-5")[0].text == "5"
    assert t.insert(t.SEdit(), _rules(numeric=True, negative=True), "-5-")[0].text == "-5"
    assert t.insert(t.SEdit(), _rules(time=True), "12:3x0")[0].text == "12:30"


def test_filename_characters_and_square_brackets_are_refused_by_their_flags():
    assert t.insert(t.SEdit(), _rules(filename=True), 'a/b:c"')[0].text == "abc"
    assert t.insert(t.SEdit(), _rules(), "a[b]")[0].text == "ab"  # brackets are off by default
    assert t.insert(t.SEdit(), _rules(brackets=True), "a[b]")[0].text == "a[b]"
    assert t.insert(t.SEdit(), _rules(), "a/b")[0].text == "a/b"


def test_a_new_line_goes_into_a_multiline_field_only():
    assert t.insert(t.SEdit(), _rules(multiline=True), "a\r\nb")[0].text == "a\nb"
    assert t.insert(t.SEdit(), _rules(), "a\nb") == (t.SEdit("ab", 2), True)
    assert t.insert(t.SEdit(), _rules(), "a\tb")[0].text == "ab"  # no control characters


def test_the_defaults_accept_on_lost_focus_and_nothing_else():
    rule = _rules()
    assert rule.is_accepting_on_lost and not (rule.is_keeping_focus or rule.is_multiline or rule.is_clipboard)
    assert not _rules(lost=False).is_accepting_on_lost


def test_the_text_goes_to_text_and_displayed_text_and_a_password_shows_stars():
    rule = _rules(password=True)
    edit = t.SEdit("secret", 6)
    assert t.values(rule, edit, False) == {(t.TEXT,): "secret", (t.DISPLAYED,): "******", (t.INVALID,): False}
    assert t.values(_rules(), edit, True)[(t.DISPLAYED,)] == "secret"
    assert t.values(_rules(), edit, True)[(t.INVALID,)] is True


def test_a_search_box_keeps_its_text_in_search_text_and_shows_its_delete_button_while_there_is_one():
    rule = t.rules(True, lambda _uid, default: default)
    assert t.values(rule, t.SEdit("ab", 2), False) == {(t.SEARCH_TEXT,): "ab", (t.DELETE_VISIBLE,): True}
    assert t.values(rule, t.SEdit(), False)[(t.DELETE_VISIBLE,)] is False
    assert t.focus_values(rule, True) == {(t.SEARCH_FOCUSED,): True}
    assert t.focus_values(_rules(), True) == {}  # a text field has no such flag


def test_the_line_drawn_under_the_field_shows_the_caret_and_the_selection():
    assert t.line(t.SEdit("abc", 1), _rules()) == "a|bc"
    assert t.line(t.SEdit("abc", 3, 1), _rules()) == "a[bc]"
    assert t.line(t.SEdit("abc", 3), _rules(password=True)) == "***|"
