"""The placeholders of a game's texts, for every app: the tokens a game fills in at run time found in a text, compared
between two texts, checked against the names a game knows, and filled for a preview (no Qt).

``tokens(text)`` finds them: ``[TAG argument]`` (Anno 2205, 1800, 2070) and ``{expression}`` (Anno 117). ``issues``
is the one check every app asks; ``fill`` draws a text with each token replaced; ``whole`` widens a range to whole
tokens, which is how an editor keeps one intact (``suite.widgets.tokenbox``). docs/apps/text-editor.md,
"Placeholders".
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass

BRACKET, BRACE = "bracket", "brace"
MISSING, EXTRA, UNKNOWN, MALFORMED = "missing", "extra", "unknown", "malformed"
_BRACKET = re.compile(r"\[[^\[\]\r\n]{1,100}\]")
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# a tag's opening bracket that its line never closes, and a pair of brackets with nothing between
_UNCLOSED = re.compile(r"\[[A-Z_]{2}[^\[\]\r\n]*(?=\[|$)", re.M)
_EMPTY = re.compile(r"\[\s*\]")
# [I] the samples of a preview: the game's values are the running game's, so a tag is shown by what its name says
_NUMBER_WORDS = {"AMOUNT", "COUNT", "COUNTER", "VALUE", "NUMBER", "LEVEL", "LIMIT", "COST", "COSTS", "PRICE", "POINTS",
                 "SUPPLY", "CURRENT", "DEMAND", "PROVIDED", "CAPACITY", "BALANCE", "FACTOR"}  # fmt: skip
_TIME_WORDS = {"TIME", "TIMER", "DURATION"}
_NAME_WORDS = {"NAME", "GUIDNAME", "ASSET", "OBJECT", "SESSION", "GOODS", "GOOD", "PRODUCT", "REGION", "VEHICLE",
               "CHARACTER", "CORPORATION", "BUILDING", "CATEGORY"}  # fmt: skip
_KEY_WORDS = {"KEYBINDING", "SHORTCUT"}
SAMPLE_NUMBER, SAMPLE_TIME, SAMPLE_PERCENT, SAMPLE_NAME, SAMPLE_VALUE = "12", "1:30", "50%", "Name", "…"
SAMPLE_KEY = "Key"


@dataclass(frozen=True)
class SToken:
    """One placeholder of a text: its place, its words as written and its form."""

    start: int
    end: int
    text: str
    form: str  # BRACKET or BRACE

    @property
    def name(self) -> str:
        """A tag's name (``GUIDNAME`` of ``[GUIDNAME 12]``); empty for an expression."""
        return self.text[1:-1].split(" ", 1)[0] if self.form == BRACKET else ""

    @property
    def argument(self) -> str:
        """What follows a tag's name (``12`` of ``[GUIDNAME 12]``); an expression's inside."""
        inside = self.text[1:-1]
        return inside.partition(" ")[2].strip() if self.form == BRACKET else inside


@dataclass(frozen=True)
class SIssue:
    """Something wrong with a text's placeholders: ``kind`` is MISSING, EXTRA, UNKNOWN or MALFORMED."""

    kind: str
    token: str


def _brace_spans(text: str) -> tuple[list[tuple[int, int]], bool]:
    """The outermost ``{...}`` groups of a text by their places, and whether every brace has its partner."""
    out, depth, start, is_closed = [], 0, 0, True
    for index, character in enumerate(text):
        if character == "{":
            if depth == 0:
                start = index
            depth += 1
        elif character == "}":
            if depth == 0:
                is_closed = False
                continue
            depth -= 1
            if depth == 0:
                out.append((start, index + 1))
    return out, is_closed and depth == 0


def braces(text: str) -> tuple[list[str], bool]:
    """The ``{...}`` groups of a text, nesting kept (117's expressions and holes), and whether all were closed."""
    spans, is_closed = _brace_spans(text)
    return [text[start:end] for start, end in spans], is_closed


def tokens(text: str) -> list[SToken]:
    """The placeholders of a text in reading order: ``{expression}`` groups, and ``[Tags]`` outside them."""
    spans, _ = _brace_spans(text)
    found = [SToken(start, end, text[start:end], BRACE) for start, end in spans]
    for match in _BRACKET.finditer(text):
        if not any(start <= match.start() < end for start, end in spans):
            found.append(SToken(match.start(), match.end(), match.group(), BRACKET))
    return sorted(found, key=lambda token: token.start)


def placeholders(text: str) -> list[str]:
    """The tokens a translation must carry over unchanged, as written."""
    return [token.text for token in tokens(text)]


def compare(source: str, target: str) -> tuple[list[str], list[str]]:
    """The placeholders ``target`` lacks and the ones it has beyond ``source``'s (the same set, in any order)."""
    wanted, found = Counter(placeholders(source)), Counter(placeholders(target))
    return sorted((wanted - found).elements()), sorted((found - wanted).elements())


def malformed(text: str) -> list[str]:
    """What looks like a placeholder and is none: a tag's bracket left open, empty brackets, a brace alone."""
    found = [match.group().rstrip() for match in _UNCLOSED.finditer(text)] + _EMPTY.findall(text)
    if not _brace_spans(text)[1]:
        found.append("{" if text.count("{") > text.count("}") else "}")
    return found


def unknown(text: str, known: Collection[str], arguments: Mapping[str, Collection[str]] | None = None) -> list[str]:
    """The tags of ``text`` whose name is not in ``known`` (a game's tag names), and those whose argument is not
    one of the names ``arguments`` lists for that tag (``GUI_COLOR`` -> the colour names)."""
    found = []
    for token in tokens(text):
        if token.form != BRACKET or not _NAME.fullmatch(token.name):
            continue
        allowed = (arguments or {}).get(token.name)
        if token.name not in known or (allowed is not None and token.argument not in allowed):
            found.append(token.text)
    return found


def issues(
    source: str,
    target: str,
    known: Collection[str] | None = None,
    arguments: Mapping[str, Collection[str]] | None = None,
) -> list[SIssue]:
    """Everything wrong with the placeholders of ``target`` held against ``source`` (the text it stands for: the
    source language's, or the game's own). ``known``: the game's tag names, None where a game lists none; a tag the
    source itself holds is never unknown."""
    missing, extra = compare(source, target)
    out = [SIssue(MISSING, token) for token in missing] + [SIssue(EXTRA, token) for token in extra]
    theirs = set(malformed(source))
    out += [SIssue(MALFORMED, token) for token in dict.fromkeys(malformed(target)) if token not in theirs]
    if known is not None:
        shipped = set(placeholders(source))
        out += [
            SIssue(UNKNOWN, token) for token in dict.fromkeys(unknown(target, known, arguments)) if token not in shipped
        ]
    return out


def sample(token: SToken) -> str:
    """A readable stand-in for what the running game puts in a token's place, by the words of its name."""
    words = token.name.upper().split("_")
    if "PERCENT" in words or "PERCENTAGE" in words:
        return SAMPLE_PERCENT
    if _KEY_WORDS.intersection(words):
        return SAMPLE_KEY
    if _TIME_WORDS.intersection(words):
        return SAMPLE_TIME
    if words and words[-1] in _NAME_WORDS:
        return SAMPLE_NAME
    if _NUMBER_WORDS.intersection(words):
        return SAMPLE_NUMBER
    if _NAME_WORDS.intersection(words):
        return SAMPLE_NAME
    return " ".join(word.lower() for word in words if word) or SAMPLE_VALUE


def fill(text: str, resolve: Callable[[SToken], str | None] | None = None) -> str:
    """``text`` with every placeholder replaced: by ``resolve(token)`` where it gives a text, else by ``sample``."""
    pieces, cursor = [], 0
    for token in tokens(text):
        found = resolve(token) if resolve is not None else None
        pieces += [text[cursor : token.start], sample(token) if found is None else found]
        cursor = token.end
    return "".join([*pieces, text[cursor:]])


def utf16_index(text: str, index: int) -> int:
    """A place in ``text`` counted in UTF-16 units, as Qt's text cursor counts: a character beyond the basic plane
    is two there."""
    return index if text.isascii() else len(text[:index].encode("utf-16-le")) // 2


def text_index(text: str, units: int) -> int:
    """The index into ``text`` of a place counted in UTF-16 units (``utf16_index`` the other way)."""
    if text.isascii():
        return units
    seen = 0
    for index, character in enumerate(text):
        if seen >= units:
            return index
        seen += 2 if ord(character) > 0xFFFF else 1
    return len(text)


def spans(text: str) -> tuple[tuple[int, int], ...]:
    """Where the placeholders of a text stand (start, end), for a view that marks them."""
    return tuple((token.start, token.end) for token in tokens(text))


def inside(text: str, position: int) -> SToken | None:
    """The token ``position`` lies strictly inside (a caret there would break it), None for none."""
    return next((token for token in tokens(text) if token.start < position < token.end), None)


def whole(text: str, start: int, end: int) -> tuple[int, int]:
    """The range ``start`` to ``end`` widened so that it cuts no token: one it touches from inside goes whole."""
    for token in tokens(text):
        if token.start < end and start < token.end and (start, end) != (token.start, token.end):
            start, end = min(start, token.start), max(end, token.end)
    return start, end
