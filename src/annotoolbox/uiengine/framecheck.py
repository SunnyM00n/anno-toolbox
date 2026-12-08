"""The layout checks on a placed file: texts wider than their box, pictures past a screen-sized frame and pieces of
one screen over each other (``overlapcheck``), read from the layout engine's frame.

``frame_findings(ctx, frame, is_placed)`` and ``overlap_findings(files, key, frame)`` give ``SFrameFinding`` rows
(``uicore.framerules``, where the rules are); ``recorded_findings`` those where the game's recordings differ from
what was computed; ``shown_parts(files)`` the pictures' shown parts (``reset``). docs/ui/phoenix-engine.md 3.4.
"""

from __future__ import annotations

import weakref
from collections.abc import Callable

from ..uicore import framerules, overlapcheck
from ..uicore.framerules import SFrameFinding
from . import elements
from .pictures import CPictures


def frame_findings(ctx, frame, is_placed: bool = False) -> list[SFrameFinding]:
    """``uicore.framerules.frame_findings`` with the context's measure of a text."""
    return framerules.frame_findings(ctx.text_size, frame, is_placed)


def overlap_findings(files, key: str, frame, alternatives: frozenset[str] = frozenset(),
                     layered: frozenset[frozenset[str]] = frozenset(),
                     game_placed: frozenset[str] = frozenset()) -> list[SFrameFinding]:  # fmt: skip
    """The pieces of a placed screen that overlap where they should not (``overlapcheck``), one finding a pair, a
    picture judged where its pixels show; ``alternatives``, ``layered`` and ``game_placed`` as ``overlapcheck``
    takes them."""
    screen = overlapcheck.pieces(frame, instance_namer(files, key, frame), game_placed)
    return [
        SFrameFinding(
            "overlap", overlapcheck.describe(a, b), ("overlap", a.kind, a.name, b.kind, b.name), (a.rect, b.rect)
        )  # fmt: skip
        for a, b in overlapcheck.faults(screen, alternatives, layered, shown_parts(files))
    ]


def recorded_findings(ctx, files, key: str, frame) -> list[SFrameFinding]:
    """Where the preview computed a value the game's recordings held otherwise (``CContext.m_conflicts``), for the
    files this frame places: the computed value is shown."""
    noted = list(ctx.m_conflicts.values())
    if not noted:
        return []
    names: dict[str, dict[str, str]] = {}  # file GUID -> name CRC -> the widget's name
    for file_key in sorted(frame_keys(key, frame)):
        root = files.root(file_key)
        if root is None:
            continue
        top = elements.tree(root)
        held = names.setdefault(top.guid or "", {})
        for element in top.walk():
            if (crc := elements.crc_key(element)) is not None and element.named:
                held[crc[4:]] = str(element.name)
    return [
        SFrameFinding("recorded", found.describe(names[found.file].get(found.widget, "")), ("recorded", *found.key), ())
        for found in sorted(noted, key=lambda found: found.key)
        if found.file in names
    ]


_g_parts: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # the UI files -> their pictures' shown parts


def shown_parts(files) -> overlapcheck.CShownParts:
    """The shown parts of the pictures of ``files`` (``overlapcheck.CShownParts``), kept while the files are."""
    if files not in _g_parts:
        _g_parts[files] = overlapcheck.CShownParts(CPictures(files))
    return _g_parts[files]


def reset() -> None:
    """Forget the kept shown parts (``shown_parts``)."""
    _g_parts.clear()


def frame_keys(key: str, frame) -> set[str]:
    """The widget files a placed frame is made of: the file itself and every file placed in it."""
    keys, stack = {key}, list(frame.spans)
    while stack:
        span = stack.pop()
        keys.add(span.key)
        stack += span.inner
    return keys


def instance_namer(files, key: str, frame) -> Callable[[object], str]:
    """A placing's name (``playstate.SSpan``): the instance's name in the file that places it, a list's copy with
    its index; the placed file's key where the instance has no name."""
    names: dict[str, str] = {}
    for file_key in sorted(frame_keys(key, frame)):
        root = files.root(file_key)
        for element in elements.tree(root).walk() if root is not None else ():
            if element.guid and element.named:
                names.setdefault(element.guid, element.name)

    def name_of(span) -> str:
        guid, index = span.trail[-1] if span.trail else ("", None)
        name = str(names.get(guid or "", span.key[:13]))
        return name if index is None else f"{name}[{index}]"

    return name_of
