"""What a translation must keep: placeholders, markup, line breaks, and what is only worth a warning (docs/apps/text-editor.md,
"What is checked"). Pure functions over two strings, the rest of the app asks ``check`` per text.

``check(source, target, one_line=...)`` returns ``SProblem``s, errors first. The placeholders are the core's
(``gamedata.texts.texttokens``: one parser and one check for every app), ``tags`` the markup it compares.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from ...infra.i18n import tr
from ..texttags import STextTags
from . import texttokens

ERROR, WARNING, HINT = "error", "warning", "hint"
_TAG = re.compile(r"</?[A-Za-z][^<>]*>|</>")
_VOID = {"br", "img", "hr", "custom-properties", "trigger", "icon"}  # tags that are never closed
_LONG_FACTOR, _LONG_EXTRA = 1.4, 12


@dataclass(frozen=True)
class SProblem:
    severity: str
    kind: str  # placeholder, markup, braces, break, breaks, length, ends
    message: str


def tags(text: str) -> list[str]:
    """The rich-text tags of a text, as one spelling (``<br />`` is ``<br/>``)."""
    return [re.sub(r"\s*/>$", "/>", tag) for tag in _TAG.findall(text)]


def _markup(text: str) -> list[str]:
    """The tags that must match: ``<br/>`` is left to the line break check (a translator may break lines elsewhere)."""
    return [tag for tag in tags(text) if _name(tag) != "br"]


def _name(tag: str) -> str:
    found = re.match(r"</?\s*([A-Za-z][\w-]*)", tag)
    return found.group(1).lower() if found is not None and tag != "</>" else ""


def unbalanced(text: str) -> list[str]:
    """The tags a text leaves open or closes without opening (``</>`` closes the last one)."""
    stack, bad = [], []
    for tag in tags(text):
        name = _name(tag)
        if tag.endswith("/>") or name in _VOID:
            continue
        if tag.startswith("</"):
            if name and stack and stack[-1] == name or (not name and stack):
                stack.pop()
            else:
                bad.append(tag)
        else:
            stack.append(name)
    return bad + [f"<{name}>" for name in stack]


def breaks(text: str) -> int:
    """How many line breaks a text holds: real ones and ``<br/>``."""
    return text.count("\n") + len(re.findall(r"<br\s*/?>", text, re.I))


def _differences(source: list[str], target: list[str]) -> tuple[list[str], list[str]]:
    missing, extra = Counter(source) - Counter(target), Counter(target) - Counter(source)
    return sorted(missing.elements()), sorted(extra.elements())


def is_too_long(source: str, target: str) -> bool:
    """Whether ``target`` is much longer than ``source`` (the text may not fit where the source does)."""
    return len(target) > max(len(source) * _LONG_FACTOR, len(source) + _LONG_EXTRA)


def placeholder_problems(source: str, target: str, tags_known: STextTags | None = None) -> list[SProblem]:
    """What the core's one placeholder check (``gamedata.texts.texttokens.issues``) finds, in this app's words: a
    placeholder gone or added and a brace alone are errors, a broken or unknown tag a warning. ``tags_known``: the
    game's tag names, where its data lists them."""
    known = tags_known.known if tags_known is not None else None
    found = texttokens.issues(source, target, known, tags_known.arguments if tags_known is not None else None)
    out: list[SProblem] = []
    for issue in found:
        if issue.kind == texttokens.MISSING:
            out.append(SProblem(ERROR, "placeholder", tr("texts.missing_token", token=issue.token)))
        elif issue.kind == texttokens.EXTRA:
            out.append(SProblem(ERROR, "placeholder", tr("texts.token_not_source", token=issue.token)))
        elif issue.token in ("{", "}"):
            out.append(SProblem(ERROR, "braces", tr("texts.brace_no_partner")))
        elif issue.kind == texttokens.MALFORMED:
            out.append(SProblem(WARNING, "placeholder", tr("texts.broken_placeholder", token=issue.token)))
        else:
            out.append(SProblem(WARNING, "placeholder", tr("texts.unknown_placeholder", token=issue.token)))
    return out


def check(source: str, target: str, is_one_line: bool = False, tags_known: STextTags | None = None) -> list[SProblem]:
    """Everything wrong or doubtful about ``target`` as a translation of ``source``; errors first. ``is_one_line``: the
    game keeps one text per line, so a real line break would end the text. ``tags_known``: the game's tag names."""
    if not target.strip():
        return [SProblem(WARNING, "length", tr("texts.text_empty"))] if source.strip() else []
    out = placeholder_problems(source, target, tags_known)
    missing, extra = _differences(_markup(source), _markup(target))
    out += [SProblem(ERROR, "markup", tr("texts.missing_tag_token", token=token)) for token in missing]
    out += [SProblem(ERROR, "markup", tr("texts.tag_not_source", token=token)) for token in extra]
    if not (missing or extra):
        out += [
            SProblem(ERROR, "markup", tr("texts.left_open_closed_twice", token=token))
            for token in (Counter(unbalanced(target)) - Counter(unbalanced(source))).elements()
        ]
    if is_one_line and "\n" in target:
        out.append(SProblem(ERROR, "break", tr("texts.game_keeps_one_text_per")))
    elif breaks(source) != breaks(target):
        out.append(
            SProblem(
                WARNING,
                "breaks",
                tr("texts.line_breaks_source", target=breaks(target), source=breaks(source)),
            )
        )
    if is_too_long(source, target):
        out.append(
            SProblem(
                WARNING,
                "length",
                tr(
                    "texts.characters_source_not_fit",
                    target=len(target),
                    source=len(source),
                ),
            )
        )
    if (source[:1].isspace(), source[-1:].isspace()) != (target[:1].isspace(), target[-1:].isspace()):
        out.append(SProblem(HINT, "ends", tr("texts.space_break_end_differs_source")))
    return sorted(out, key=lambda problem: (ERROR, WARNING, HINT).index(problem.severity))
