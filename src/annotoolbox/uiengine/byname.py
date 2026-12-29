"""The by-name pass, without Qt: the content a file names by value instead of by asset reference (docs/ui-editor-rework.md,
section 3 and F3).

A text line (a widget's ``LocalizationId``), a picture by name (``DynamicImageId``) and a sound (a ``Sound`` component's
``SoundGUID``) are written as a value, so the reference reader does not see them. ``found_in`` lists them in one file, from
the widgets' own fields and from the values a container gives; ``of_the_game`` keeps those the game's own data holds,
through resolvers the caller supplies (what the game's texts, pictures and audio are is the caller's to say).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from ..formats import phoenixedit, phoenixfields

TEXT, PICTURE, SOUND = "text", "picture", "sound"
LOCALIZATION_ID = phoenixedit.BUILTIN["LocalizationId"]
IMAGE_ID = phoenixedit.BUILTIN["DynamicImageId"]
SOUND_GUID = 0x72E307E8  # the ``Sound`` component's property that names the audio asset
FIELDS = (("LocalizationId", TEXT), ("DynamicImageId", PICTURE))
PATHS = {LOCALIZATION_ID: TEXT, IMAGE_ID: PICTURE, SOUND_GUID: SOUND}  # the last id of a value's path -> what it names


@dataclass(frozen=True)
class SByName:
    """One name in a file: its ``kind``, its ``value`` (a line id text, an image id, an audio GUID), the ``referrer`` file
    and the widget it stands on (``where``)."""

    kind: str
    value: str
    referrer: str
    where: str = ""


def _payload(value: object) -> object:
    """The plain value inside a typed one (``(code, payload)``)."""
    return value[1] if isinstance(value, tuple) and len(value) == 2 else value


def found_in(root: dict, referrer: str) -> list[SByName]:
    """Every name the file ``root`` writes by value: a widget's text and picture fields, and the values a container gives
    for them or for a sound's asset. A name is listed once per widget."""
    found: dict[tuple[str, str, str], SByName] = {}
    for node in phoenixedit.walk(root):
        where = phoenixedit.object_name(node) or ""
        for field, kind in FIELDS:
            value = phoenixfields.get(node, field)
            if isinstance(value, str) and value:
                found[(kind, value, where)] = SByName(kind, value, referrer, where)
        for given in phoenixedit.objects(node, "PropertyValues"):
            path = phoenixfields.get(given, "PropertyIdPath", []) or []
            kind = PATHS.get(path[-1]) if path else None
            value = _payload(phoenixfields.get(given, "Value"))
            if (
                kind is not None
                and isinstance(value, (str, int))
                and not isinstance(value, bool)
                and value not in ("", 0)
            ):
                found[(kind, str(value), where)] = SByName(kind, str(value), referrer, where)
    return list(found.values())


def of_the_game(names: Iterable[SByName], is_game: Callable[[SByName], bool]) -> list[SByName]:
    """The names the game's own data holds (``is_game`` says it for one name)."""
    return [each for each in names if is_game(each)]


def counts(names: Iterable[SByName]) -> dict[str, int]:
    """How many different names of each kind (text, picture, sound)."""
    once = {(each.kind, each.value) for each in names}
    return {kind: sum(1 for k, _v in once if k == kind) for kind in (TEXT, PICTURE, SOUND)}
