"""What a translated interface text must keep: the ``{places}`` of the English text, its access-key ``&`` marks, the
markup the Texts app's checks already know, and no space surprises; plus the preview of a text.

``check(english, text)`` returns ``SProblem``s (errors first); ``preview(text)`` is the text as a window would show it
(places filled with their names, the access key underlined, as HTML).
"""

from __future__ import annotations

import html
import re
import string
from collections import Counter

from ..gamedata.texts import checks
from ..gamedata.texts.checks import ERROR, HINT, WARNING, SProblem
from ..infra import i18n
from ..infra.i18n import tr

_ACCESS = re.compile(r"&(?!&)\S")
_OWN = {"placeholder", "braces"}  # the Texts app's token checks: here the {places} are format places, checked below
_PRINTF = re.compile(
    r"%(?:\([^)]*\))?[-+#0]*\d*(?:\.\d+)?[sdifuxXoeEgGcr]"
)  # a ``%s`` or ``%(name)d`` of a C-style text


def forms_of(entry: i18n.Entry) -> list[str]:
    return list(entry) if isinstance(entry, list) else [entry]


def access_keys(text: str) -> int:
    """How many access-key marks a text holds (``&F``; ``&&`` is a plain ampersand)."""
    return len(_ACCESS.findall(text.replace("&&", "")))


def _printf_tokens(text: str) -> Counter[str]:
    """The ``%s``-style places of a text (``%%`` is a plain percent sign), counted: a place may not be dropped twice."""
    return Counter(_PRINTF.findall(text.replace("%%", "")))


def is_too_long(english: i18n.Entry, text: i18n.Entry | None) -> bool:
    """Whether a form of ``text`` is much longer than the same form of ``english`` (the Texts app's rule)."""
    if text is None:
        return False
    return any(
        checks.is_too_long(source, form) for form, source in zip(forms_of(text), forms_of(english) * 2, strict=False)
    )


def _format_error(text: str) -> str | None:
    try:
        list(string.Formatter().parse(text))
    except ValueError as error:
        return str(error)
    return None


def check_form(english: str, text: str, wanted: set[str]) -> list[SProblem]:
    """The problems of one form (a text, or the singular or the plural of a count)."""
    if not text.strip():
        return []
    if (said := _format_error(text)) is not None:
        return [SProblem(ERROR, "format", tr("translate.bad_format", error=said))]
    found = i18n.places(text) - {"n"}
    out = [SProblem(ERROR, "place", tr("translate.missing_place", place=name)) for name in sorted(wanted - found)]
    out += [SProblem(ERROR, "place", tr("translate.extra_place", place=name)) for name in sorted(found - wanted)]
    wanted_tokens, tokens = _printf_tokens(english), _printf_tokens(text)
    out += [
        SProblem(ERROR, "place", tr("translate.missing_place", place=name)) for name in sorted(wanted_tokens - tokens)
    ]
    out += [
        SProblem(ERROR, "place", tr("translate.extra_place", place=name)) for name in sorted(tokens - wanted_tokens)
    ]
    wanted_keys, keys = access_keys(english), access_keys(text)
    if keys > 1:
        out.append(SProblem(WARNING, "access", tr("translate.access_many")))
    elif wanted_keys != keys:
        out.append(SProblem(WARNING, "access", tr("translate.access_differs", english=wanted_keys, found=keys)))
    out += [problem for problem in checks.check(english, text) if problem.kind not in _OWN and problem.kind != "length"]
    if text != text.strip() and english == english.strip():
        out.append(SProblem(WARNING, "space", tr("translate.space_at_end")))
    if "  " in text and "  " not in english:
        out.append(SProblem(HINT, "space", tr("translate.double_space")))
    return out


def check(english: i18n.Entry, text: i18n.Entry | None) -> list[SProblem]:
    """Everything wrong or doubtful about ``text`` as the translation of ``english`` (a count's entry is a pair);
    an entry that is not there has no problems, it is missing."""
    if text is None:
        return []
    plural = isinstance(english, list)
    if plural != isinstance(text, list) or (plural and len(text) != 2):
        said = tr("translate.shape_pair") if plural else tr("translate.shape_one")
        return [SProblem(ERROR, "shape", said)]
    wanted = set().union(*(i18n.places(entry_form) for entry_form in forms_of(english))) - {"n"}
    out: list[SProblem] = []
    for form, source in zip(forms_of(text), forms_of(english) * 2, strict=False):
        out += check_form(source, form, wanted)
    if (
        plural
        and any(not entry_form.strip() for entry_form in forms_of(text))
        and any(entry_form.strip() for entry_form in forms_of(text))
    ):
        out.append(SProblem(ERROR, "shape", tr("translate.shape_pair")))
    return sorted(out, key=lambda problem: (ERROR, WARNING, HINT).index(problem.severity))


def preview(text: str) -> str:
    """The text as a window would show it, as HTML: each ``{place}`` as its name in angle quotes, the access key
    underlined, a ``&&`` an ampersand."""
    out = []
    for literal, name, _spec, _conv in _parse(text):
        out.append(_mnemonic(literal))
        if name is not None:
            out.append(f"<i>‹{html.escape(name or '0')}›</i>")
    return "".join(out)


def _parse(text: str):
    try:
        return list(string.Formatter().parse(text))
    except ValueError:
        return [(text, None, None, None)]


def _mnemonic(literal: str) -> str:
    safe = html.escape(literal).replace("&amp;&amp;", "\0")
    safe = re.sub(r"&amp;(\S)", r"<u>\1</u>", safe)
    return safe.replace("\0", "&amp;").replace("\n", "<br>")
