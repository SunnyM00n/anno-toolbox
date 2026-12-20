"""A text on screen to the string ids it can be, and an id to the text it shows: the active language's own texts as
patterns (a ``{place}`` matches any text), so nothing has to be recorded when a label is set and a normal run pays
nothing. No Qt.

``Index.ids_for(text)`` lists the ids a shown text can come from (an exact text first, then by pattern);
``Index.pattern(ident)`` is the compiled pattern of one id; ``strip_access(text)`` drops the ``&`` marks.
"""

from __future__ import annotations

import re
import string

from ..infra import i18n
from .langcheck import forms_of

MIN_LITERAL = 2  # a pattern made of places alone ("{name}") would match every text


def strip_access(text: str) -> str:
    """A text without its access-key marks (``&&`` stays one ``&``)."""
    return re.sub(r"&(&?)", r"\1", text)


def _regex(form: str) -> re.Pattern | None:
    parts, literal = [], 0
    try:
        parsed = list(string.Formatter().parse(form))
    except ValueError:
        return None
    for chunk, name, _spec, _conv in parsed:
        parts.append(re.escape(chunk))
        literal += len(chunk.strip())
        if name is not None:
            parts.append(".*?")
    if literal < MIN_LITERAL:
        return None
    return re.compile("".join(parts), re.S)


class Index:
    def __init__(self, catalog: dict[str, i18n.Entry] | None = None) -> None:
        if catalog is None:  # every id English has, each in the active language (English where it lacks it)
            catalog = {key: text for key in i18n.load_catalog(i18n.DEFAULT) if (text := i18n.text_of(key)) is not None}
        self.catalog = catalog
        self.exact: dict[str, list[str]] = {}
        self.patterns: list[tuple[re.Pattern, str]] = []
        self.by_id: dict[str, list[re.Pattern]] = {}
        for ident, entry in catalog.items():
            for form in forms_of(entry):
                plain = strip_access(form)
                if "{" not in form:
                    self.exact.setdefault(form, []).append(ident)
                    self.exact.setdefault(plain, []).append(ident)
                elif (found := _regex(plain)) is not None:
                    self.patterns.append((found, ident))
                    self.by_id.setdefault(ident, []).append(found)
                if "{" not in form:
                    self.by_id.setdefault(ident, []).append(re.compile(re.escape(plain)))

    def ids_for(self, text: str) -> list[str]:
        """The ids whose text is this shown text, exact ones first; empty when none is."""
        shown = text.strip()
        plain = strip_access(shown)
        found = list(dict.fromkeys(self.exact.get(shown, []) + self.exact.get(plain, [])))
        if not found:
            found = list(dict.fromkeys(ident for pattern, ident in self.patterns if pattern.fullmatch(plain)))
        return found

    def shows(self, ident: str, text: str) -> bool:
        """Whether a shown text can be the id's."""
        plain = strip_access(text.strip())
        return any(pattern.fullmatch(plain) for pattern in self.by_id.get(ident, ()))
