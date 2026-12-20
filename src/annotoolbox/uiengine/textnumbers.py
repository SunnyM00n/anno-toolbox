"""Sample numbers as the scene's language writes them, for a value whose kind is known: a field the game's data classes
type as a number, or a variable in a game text with a number format. The sample digits are fixed (1, 2, 3 ...), so
nobody takes them for game data. ``typed(ctx, key)`` and ``variable(files, language, expression, number_format)`` are
the entries; where each convention comes from: docs/apps/ui-editor.md "Numbers and variables in the preview".
"""

from __future__ import annotations

import re
import weakref
from collections import Counter

DIGITS = "123456"
FRACTION = "56789"
# lines of 117's texts that are one unit each, with the spacing the language writes before it
PERCENT_LINE = -6914956557277510909  # "%", German " %"
MINUTE_LINE = -6905965016664578727  # "min", German " Min."
SECOND_LINE = -6917256706937648016  # "s"
_GROUPED = re.compile("(?<![\\d.,])\\d{1,3}([.,   '])\\d{3}(?!\\d)")  # a number written in thousands
# [I] no text of the game shows it: the languages that write a decimal point where the grouping does not tell
POINT_LANGUAGES = frozenset({"english", "japanese", "korean", "simplified_chinese", "traditional_chinese"})
# the digit limit a number format's name stands for (the rules of the game's ``UIConfigTextStyles``)
ROUNDED = ("rounded", "roundeddown", "roundedup", "roundedstrict", "invertedrounded", "invertedroundedstrict")
DATA_KINDS = {"integer": "integer", "number": "decimal"}  # a data class field's declared type -> a kind here
_g_marks: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # files -> {language: grouping mark}


class CTypedSample(str):
    """A made-up number of a known kind (``kind``): a placeholder, which the baseline may replace as it does a filler."""

    kind: str = ""

    def __new__(cls, text: str, kind: str) -> CTypedSample:
        found = super().__new__(cls, text)
        found.kind = kind
        return found


def group_mark(files, language: str) -> str:
    """What the language's texts write between thousands (the mark most of their grouped numbers use); where none is
    written, a comma for the decimal-point languages, else a point [I]."""
    marks = _g_marks.setdefault(files, {})
    if language not in marks:
        found = Counter(match.group(1) for text in files.texts(language).values() for match in _GROUPED.finditer(text))
        marks[language] = found.most_common(1)[0][0] if found else ("," if language in POINT_LANGUAGES else ".")
    return marks[language]


def decimal_mark(files, language: str) -> str:
    """[I] The mark the grouping leaves free: a point beside comma grouping, a comma beside point grouping, and by the
    language where thousands are set apart by a space."""
    group = group_mark(files, language)
    return {",": ".", ".": ","}.get(group, "." if language in POINT_LANGUAGES else ",")


def number(files, language: str, digits: int = 6, places: int = 0) -> str:
    """The sample number of ``digits`` whole digits and ``places`` decimals, grouped as the language does."""
    whole = DIGITS[: max(1, min(digits, len(DIGITS)))]
    first = len(whole) % 3 or 3
    groups = [whole[:first], *(whole[i : i + 3] for i in range(first, len(whole), 3))]
    out = group_mark(files, language).join(groups)
    return out + decimal_mark(files, language) + FRACTION[:places] if places else out


def percent(files, language: str) -> str:
    sign = files.texts(language).get(PERCENT_LINE)
    return f"45{sign if sign else '%'}"


def duration(files, language: str) -> str:
    """Two units, the most significant first, as the ``Duration`` format writes them, with the language's unit lines
    (the blank between the two is ours [I])."""
    texts = files.texts(language)
    return f"12{texts.get(MINUTE_LINE) or ' min'} 34{texts.get(SECOND_LINE) or ' s'}"


def formatted(files, language: str, name: str) -> str | None:
    """The sample for a number format's name (``Rounded``, ``Percentage``, ``Duration`` ...); None for a format whose
    result the preview does not know."""
    low = name.lower()
    sign = "+" if low.startswith(("signed", "invertedsigned")) else ""
    base = low.removeprefix("invertedsigned").removeprefix("signed")
    if base == "time":
        return "12:34:56"  # the ``Time`` template: HH:MM:SS
    if base == "duration":
        return duration(files, language)
    if base == "percentage":
        return sign + percent(files, language)
    if base == "currency":
        return number(files, language, 4, 2)
    if base == "roundedlong":
        return number(files, language)
    if base in ROUNDED or (sign and base == "rounded"):
        return sign + number(files, language, 5)
    limited = re.fullmatch(r"rounded(?:down)?limit(\d)", base)
    if limited:
        return number(files, language, int(limited.group(1)))
    if base.startswith(("decimal", "needattributes", "2decimal")):
        limit = {"decimallimit2": 2, "decimallimit3": 3}.get(base, 4)
        return sign + number(files, language, limit, 2 if base.startswith("2") else 1)
    return None


def variable(files, language: str, expression: str, number_format: str) -> str | None:
    """The sample a game text's variable shows where its kind is known: by its number format (``{x ~Rounded}``) or by
    a numeric hole's own format (``{:.0f}``); None for any other (it stays as written)."""
    if number_format:
        return formatted(files, language, number_format)
    hole = re.fullmatch(r"\d*:\.(\d)f", expression)
    if hole is None:
        return None
    places = int(hole.group(1))
    return "12" + (decimal_mark(files, language) + FRACTION[:places] if places else "")


def shaped(files, language: str, recorded: str) -> str:
    """A sample of the shape of a number the game showed (``recorded``: as the German or English recordings write it):
    as many whole digits and decimals, its signs and marks, grouped, pointed and with the percent sign as ``language``
    writes them. Never the recorded digits."""

    def sample(match: re.Match) -> str:
        parts = re.split("([.,])", match.group())
        decimals = len(parts) > 1 and len(parts[-1]) != 3  # three digits after the last mark: a thousands group
        whole = "".join(parts[: -2 if decimals else None]).replace(".", "").replace(",", "")
        places = min(len(parts[-1]), len(FRACTION)) if decimals else 0
        if len(parts) == (3 if decimals else 1):  # written without a group: stays so
            out = DIGITS[: min(len(whole), len(DIGITS))]
            return out + decimal_mark(files, language) + FRACTION[:places] if places else out
        return number(files, language, len(whole), places)

    out = re.sub(r"\d+(?:[.,]\d+)*", sample, recorded)
    sign = files.texts(language).get(PERCENT_LINE)
    return re.sub(r"\s*%", lambda _: sign, out) if sign else out


def declared_type(classes: dict, names: list[str]) -> str | None:
    """The type the data classes (``viewmodels.CViewModels.m_classes``) declare for the last field of a path of field
    names, following the classes the fields before it name; None where they do not agree on one."""
    reached: set[str] | None = None  # the classes the path stands in, None: any
    types: set[str] = set()
    for name in names:
        found = [f for key, data in classes.items() if reached is None or key in reached for f in data.fields
                 if f.name == name]  # fmt: skip
        if not found and reached is not None:
            found = [f for data in classes.values() for f in data.fields if f.name == name]
        types = {f.type for f in found}
        named = {part for f in found for part in f.type.strip("()[]").split("|") if part.startswith("rdgs.")}
        reached = named or None
    return next(iter(types)) if len(types) == 1 else None


def typed(ctx, key: str) -> CTypedSample | None:
    """The sample for the game value ``key`` a text shows, where the data classes type it as a number; None without
    game data or for any other type."""
    game = getattr(ctx, "m_game_data", None)
    if game is None:
        return None
    kind = DATA_KINDS.get(declared_type(game.m_data_classes, game.walk(key).names) or "")
    if kind is None:
        return None
    places = 1 if kind == "decimal" else 0
    digits = 4 if places else 6
    return CTypedSample(number(ctx.m_files, ctx.m_language, digits, places), kind)
