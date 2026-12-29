"""What damages a text file on its way to disk: bytes that are not UTF-8, CRLF line endings where LF belongs and control
characters.

A control character in a text almost always comes from an escape read one level too early (``"\\0"`` inside a string that
is itself inside a string) and CRLF from a platform's text mode; both are invisible in an editor and break the file
later. ``damage(data)`` reads bytes, ``damage_of_text(text)`` a string; each returns what is wrong, none for a clean
text. The asset editor refuses to save a text that is damaged (``describe`` says what). Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass

ALLOWED = frozenset({9, 10})  # tab and newline; a carriage return is allowed only inside a CRLF pair
NOT_UTF8, CRLF, CONTROL = "not_utf8", "crlf", "control"


@dataclass(frozen=True)
class SDamage:
    """One finding: its ``kind`` (``NOT_UTF8``, ``CRLF``, ``CONTROL``), the ``line`` it is on (1-based; 0 for the whole
    text) and for ``NOT_UTF8`` the byte, for ``CONTROL`` the code points, in ``detail``."""

    kind: str
    line: int = 0
    detail: tuple[int, ...] = ()


def damage_of_text(text: str, wants_lf: bool = True) -> list[SDamage]:
    """The damage of ``text``: CRLF (when ``wants_lf``) once for the text, and per line its control characters (a lone
    carriage return counts as one; the CR of a CRLF pair does not)."""
    found = [SDamage(CRLF)] if wants_lf and "\r\n" in text else []
    for number, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        bad = sorted({ord(c) for c in line if (ord(c) < 32 and ord(c) not in ALLOWED) or ord(c) == 127})
        if bad:
            found.append(SDamage(CONTROL, number, tuple(bad)))
    return found


def damage(data: bytes, wants_lf: bool = True) -> list[SDamage]:
    """The damage of the bytes of a text file: not UTF-8 (the first bad byte, nothing else is read), else
    ``damage_of_text``."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [SDamage(NOT_UTF8, 0, (exc.start,))]
    return damage_of_text(text, wants_lf)


def damage_in(value: object, where: str = "", wants_lf: bool = False) -> list[tuple[str, SDamage]]:
    """The damage of every string inside ``value`` (dicts, lists and tuples searched, keys included), each with the path
    to it (``texts.en.123``); what an editor checks before it writes values it keeps as data. A value may hold CRLF (a
    text pasted on Windows): only a control character is damage unless ``wants_lf``."""
    if isinstance(value, str):
        return [(where, found) for found in damage_of_text(value, wants_lf)]
    if isinstance(value, dict):
        out: list[tuple[str, SDamage]] = []
        for key, item in value.items():
            name = f"{where}.{key}" if where else str(key)
            out += [(name, found) for found in damage_of_text(key, wants_lf)] if isinstance(key, str) else []
            out += damage_in(item, name, wants_lf)
        return out
    if isinstance(value, (list, tuple)):
        return [pair for index, item in enumerate(value) for pair in damage_in(item, f"{where}[{index}]", wants_lf)]
    return []


class CTextDamaged(ValueError):
    """A text an editor was about to write is damaged; ``found`` says where (``damage_in``)."""

    def __init__(self, found: list[tuple[str, SDamage]]) -> None:
        self.found = found
        shown = "; ".join(f"{where}: {describe(item)}" for where, item in found[:5])
        more = f" (and {len(found) - 5} more)" if len(found) > 5 else ""
        super().__init__(f"not saved, the text is damaged: {shown}{more}")


def require_clean(value: object) -> None:
    """Raise ``CTextDamaged`` when a string inside ``value`` is damaged: the editors' save calls this before a write."""
    found = damage_in(value)
    if found:
        raise CTextDamaged(found)


def describe(found: SDamage) -> str:
    """One finding in English, as the repository's check prints it after the file's name."""
    if found.kind == NOT_UTF8:
        return f"not UTF-8 at byte {found.detail[0]}"
    if found.kind == CRLF:
        return "CRLF line endings, LF is kept"
    names = ", ".join(f"U+{code:04X}" for code in found.detail)
    return f"line {found.line}: control character {names} (write it as an escape or bytes(), not raw)"
