"""Text entry in Play mode: typing in a ``TextField`` (over the editor's ``InputText``) and a ``SearchInput``, as pure
rules on an ``SEdit`` (text, caret, the selection's other end). ``playmode`` brings the keys and keeps what ``values``
gives: ``Text`` live (``SearchText`` for the search box), ``DisplayedText`` (stars with ``PasswordMode``), the
flags' key filters, ``AcceptTextInput`` on Enter and on lost focus. The keys follow the game (2026-12-06, [E]) but
Backspace and which clipboard Ctrl+C, X, V use [I]; the accept step, the filters and the writers of ``DisplayedText``
and ``InvalidInput`` are not known [I]. docs/ui-editor.md "Play mode" lists every rule.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

TEXT_FIELDS = frozenset({"9e09a49e", "c9dfb3c3"})  # TextField and the editor's InputText it stands on
SEARCH_INPUTS = frozenset({"ee3ad051"})
# InputText
TEXT, DISPLAYED, PASSWORD, MULTILINE, MAX_COUNT = 0x30E60884, 0x320336B3, 0x3D6E48ED, 0x3F6A33B4, 0x30970AE6
# TextField
ACCEPT, KEEP_FOCUS, ACCEPT_ON_LOST, NUMERIC, NEGATIVE = 0x3501AF9D, 0x32DDFDF9, 0x335CF32D, 0x3B28F573, 0x33CF4A42
TIME_ONLY, FILENAME, BRACKETS, INVALID, SELECT_ON_FOCUS = 0x327C4E1B, 0x3077A139, 0x314CDBE5, 0x36A9F3E5, 0x307D47CE
CLIPBOARD = 0x383516C3  # AllowSystemClipboard
# SearchInput
SEARCH_TEXT, DELETE_VISIBLE, SEARCH_FOCUSED, DELETE_RELEASED = 0x3EF0C99D, 0x3EA08980, 0x356C5694, 0x312E0D34
SEARCH_ENTRIES = (
    0x38B01190  # SearchEntriesVisual: what the box lists (filled by the game's own code) [I: the picked list]
)
FILE_BAD = frozenset('\\/:*?"<>|')
MOVES = ("Left", "Right", "Home", "End")


@dataclass(frozen=True)
class SRules:
    """What a field's flags allow (``rules``)."""

    is_search: bool = False
    maximum_character_count: int = 0  # ``MaximumCharacterCount``; 0: unlimited
    is_multiline: bool = False
    is_password: bool = False
    is_numeric: bool = False
    is_negative: bool = False
    is_time: bool = False
    is_filename: bool = False
    is_bracket: bool = False
    is_keeping_focus: bool = False
    is_accepting_on_lost: bool = True
    is_selecting_on_focus: bool = False
    is_clipboard: bool = False


@dataclass(frozen=True)
class SEdit:
    """A field being edited: its text, the caret and the other end of the selection (None: nothing selected)."""

    text: str = ""
    caret: int = 0
    anchor: int | None = None

    def span(self) -> tuple[int, int]:
        """The selected range (start, end), empty at the caret where nothing is selected."""
        low, high = sorted((self.caret, self.caret if self.anchor is None else self.anchor))
        return low, high


def rules(is_search: bool, held) -> SRules:
    """The rules of a field from its values (``held(property id, default)``)."""

    def flag(property_id: int, is_on_by_default: bool = False) -> bool:
        return bool(held(property_id, is_on_by_default))

    count = held(MAX_COUNT, 0)
    return SRules(
        is_search,
        max(0, int(count)) if isinstance(count, (int, float)) and not isinstance(count, bool) else 0,
        flag(MULTILINE), flag(PASSWORD), flag(NUMERIC), flag(NEGATIVE), flag(TIME_ONLY), flag(FILENAME), flag(BRACKETS),
        flag(KEEP_FOCUS), flag(ACCEPT_ON_LOST, True), flag(SELECT_ON_FOCUS), flag(CLIPBOARD),
    )  # fmt: skip


def begin(text: str, rule: SRules) -> SEdit:
    """A field that has just taken the focus: the caret at the end, all of it selected with ``SelectTextOnFocus``."""
    return SEdit(text, len(text), 0 if rule.is_selecting_on_focus and text else None)


def _admits(rule: SRules, before: str, char: str) -> bool:
    """Whether ``char`` may stand after the text ``before`` in a field."""
    if char == "\n":
        return rule.is_multiline
    if not char.isprintable():
        return False
    if rule.is_numeric:
        return char.isdigit() or (char == "-" and rule.is_negative and not before)
    if rule.is_time:
        return char.isdigit() or char == ":"
    if rule.is_filename and char in FILE_BAD:
        return False
    return rule.is_bracket or char not in "[]"


def insert(edit: SEdit, rule: SRules, chars: str, is_overwriting: bool = False) -> tuple[SEdit, bool]:
    """``chars`` typed or pasted at the caret, over the selection: the new state and whether any character was
    refused (a flag, the length limit). In the overwrite mode (Insert) a character replaces the one at the caret
    where nothing is selected and the caret is not at the end [E]."""
    low, high = edit.span()
    if is_overwriting and low == high and len(chars) == 1 and high < len(edit.text):
        high += 1
    head, tail, is_refused = edit.text[:low], edit.text[high:], False
    for char in chars.replace("\r\n", "\n").replace("\r", "\n"):
        if not _admits(rule, head, char) or (
            rule.maximum_character_count and len(head) + len(tail) >= rule.maximum_character_count
        ):
            is_refused = True
            continue
        head += char
    return SEdit(head + tail, len(head)), is_refused


def erase(edit: SEdit, is_forward: bool) -> SEdit:
    """Backspace (``is_forward`` False) or Delete: the selection, else the character before or after the caret."""
    low, high = edit.span()
    if low == high:
        low, high = (low, min(len(edit.text), high + 1)) if is_forward else (max(0, low - 1), high)
    return SEdit(edit.text[:low] + edit.text[high:], low)


def _line_bounds(text: str, caret: int) -> tuple[int, int]:
    """Where the line the caret is in starts and ends (the line break excluded)."""
    start = text.rfind("\n", 0, caret) + 1
    end = text.find("\n", caret)
    return start, len(text) if end < 0 else end


def _moved(edit: SEdit, target: int, is_extending: bool) -> SEdit:
    target = min(len(edit.text), max(0, target))
    if is_extending:
        return replace(edit, caret=target, anchor=edit.caret if edit.anchor is None else edit.anchor)
    return SEdit(edit.text, target)


def move(edit: SEdit, key: str, is_extending: bool, is_whole: bool = False) -> SEdit:
    """An arrow key, Home or End (``MOVES``): the caret moves, the selection grows with Shift and else ends (the
    caret then goes to the selection's edge on Left and Right). Home and End go to the start and end of the caret's
    line, with Ctrl (``is_whole``) of the whole text [E, 2026-12-06]."""
    low, high = edit.span()
    if not is_extending and low != high and key in ("Left", "Right"):
        return SEdit(edit.text, low if key == "Left" else high)
    start, end = (0, len(edit.text)) if is_whole else _line_bounds(edit.text, edit.caret)
    target = {"Left": edit.caret - 1, "Right": edit.caret + 1, "Home": start, "End": end}[key]
    return _moved(edit, target, is_extending)


def move_line(edit: SEdit, is_up: bool, is_extending: bool) -> SEdit:
    """Up or Down in a multiline field: the caret goes a line up or down at the same column (the end of a shorter
    line); on the first (last) line it stays [E for the keys, I for the column]."""
    start, end = _line_bounds(edit.text, edit.caret)
    column = edit.caret - start
    if is_up:
        if start == 0:
            return edit
        previous = _line_bounds(edit.text, start - 1)
        return _moved(edit, min(previous[0] + column, previous[1]), is_extending)
    if end >= len(edit.text):
        return edit
    following = _line_bounds(edit.text, end + 1)
    return _moved(edit, min(following[0] + column, following[1]), is_extending)


def pick(selected: int | None, count: int, key: str) -> int | None:
    """A search box's selected entry after Up or Down while it has the keyboard (of ``count`` entries; None: none).
    Up selects the last entry when none is selected, else the previous one (wrapping). Down selects the first when
    none is, else **also the previous one**: the game gives the two keys one step [E; a game bug or a reversed list,
    I]."""
    if count <= 0:
        return None
    if selected is None:
        return count - 1 if key == "Up" else 0
    return (selected - 1) % count


def jump(edit: SEdit, is_forward: bool, is_extending: bool) -> SEdit:
    """Ctrl+Left or Ctrl+Right in a text field: the caret jumps over the run of letters and digits next to it, and
    does not move where a blank stands there [E]; Shift extends the selection."""
    text, target = edit.text, edit.caret
    if is_forward:
        while target < len(text) and text[target].isalnum():
            target += 1
    else:
        while target > 0 and text[target - 1].isalnum():
            target -= 1
    if is_extending:
        return replace(edit, caret=target, anchor=edit.caret if edit.anchor is None else edit.anchor)
    return SEdit(text, target)


def cut_word(edit: SEdit) -> SEdit:
    """Ctrl+Backspace in a text field: the text is cut at the start of the run of letters and digits before the
    caret, and what stood after the caret goes too [E]."""
    start = edit.caret
    while start > 0 and edit.text[start - 1].isalnum():
        start -= 1
    return SEdit(edit.text[:start], start)


def select_all(edit: SEdit) -> SEdit:
    """The whole text selected, the caret at its end."""
    return SEdit(edit.text, len(edit.text), 0 if edit.text else None)


def selected(edit: SEdit) -> str:
    """The text that is selected."""
    low, high = edit.span()
    return edit.text[low:high]


def shown(edit: SEdit, rule: SRules) -> str:
    """The text as the field draws it: stars in the password mode."""
    return "*" * len(edit.text) if rule.is_password else edit.text


def values(rule: SRules, edit: SEdit, is_refused: bool) -> dict:
    """The values (path -> value) the typed text gives the widget: its text, the displayed text, ``InvalidInput`` (a
    text field) or the delete button's visibility (a search box: shown while there is a text)."""
    if rule.is_search:
        return {(SEARCH_TEXT,): edit.text, (DELETE_VISIBLE,): bool(edit.text)}
    return {(TEXT,): edit.text, (DISPLAYED,): shown(edit, rule), (INVALID,): is_refused}


def cleared() -> dict:
    """What ``DeleteButtonReleased`` of a search box gives it: its text empty [E] and the delete
    button hidden [I]."""
    return {(SEARCH_TEXT,): "", (DELETE_VISIBLE,): False}


def focus_values(rule: SRules, is_focused: bool) -> dict:
    """What the focus gives a search box (``TextInputFocused``); a text field has no such flag."""
    return {(SEARCH_FOCUSED,): is_focused} if rule.is_search else {}


def line(edit: SEdit, rule: SRules) -> str:
    """The text with the caret as ``|`` and the selection in brackets, for the line drawn under the field."""
    text, (low, high) = shown(edit, rule), edit.span()
    if low != high:
        return f"{text[:low]}[{text[low:high]}]{text[high:]}"
    return f"{text[: edit.caret]}|{text[edit.caret :]}"
