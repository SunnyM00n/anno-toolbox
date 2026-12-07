"""The ``Sound`` component: its ``Play`` event posts the ``Audio`` asset ``SoundGUID`` names (a Wwise event). Play mode lists
each event a press, a hover or a show fires (``event_of`` reads the asset's name and event id from the game's data) and,
where the editor can decode the event's clip, plays it (``clip_of``, over the game's banks). Nothing here is made up:
a sound the game's data does not name is listed without a name. docs/ui/117/sounds-and-movies.md "In the preview".
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass

from ...exporting import banks
from ...formats import bnk
from ...infra.i18n import tr
from ...refgraph.wwise import CWwiseIndex
from .interaction import value

GUID = "0beffa0a"
SOUND_GUID, PLAY, STOP = 0x72E307E8, 0x7D1C6CC6, 0x789E4E23
BANK, MEDIA = ".bnk", ".wem"


@dataclass(frozen=True)
class SSoundEvent:
    """A sound a widget posts: the widget's name, the ``Audio`` asset's GUID, the asset's name and its Wwise event id
    (0 and "" where the game's data does not give them)."""

    widget: str
    guid: int
    name: str
    wwise_id: int

    def line(self) -> str:
        """What the list shows: the widget, the asset's name (else its GUID) and the event id."""
        return tr("ui.play_sound", widget=self.widget or "-", name=self.name or str(self.guid), id=self.wwise_id or "-")


def event_of(ctx, hit, uid: int) -> SSoundEvent | None:
    """The sound a ``Sound`` component posts, None where it names no asset."""
    guid = value(hit, uid, SOUND_GUID, 0)
    if not isinstance(guid, int) or guid <= 0:
        return None
    game = getattr(ctx, "m_game_data", None)
    asset = game.m_assets.element(guid) if game is not None else None
    name = (asset.findtext(".//Standard/Name") or "") if asset is not None else ""
    wwise = (asset.findtext(".//WwiseID") or "") if asset is not None else ""
    return SSoundEvent(hit.element.name or "", guid, name, int(wwise) if wwise.isdigit() else 0)


_g_indexes: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # a game tree -> its event index (one per game)


def reset() -> None:
    """Forget the event indexes kept for the games' trees."""
    _g_indexes.clear()


def clip_of(tree, wwise_id: int) -> tuple[str, bytes] | None:
    """(name, bytes) of the first clip the event ``wwise_id`` plays in the game's banks, a streamed ``.wem`` or one in
    the bank; None for an id no bank has or an event with no clip. The sound editor's player decodes the bytes."""
    if tree not in _g_indexes:
        banks_of_game = [path for path in tree.m_paths if path.endswith(BANK)]
        _g_indexes[tree] = CWwiseIndex(banks_of_game, tree.exists, tree.read)
    files = _g_indexes[tree].files_of(wwise_id)
    media = next((path for path in files if path.endswith(MEDIA)), None)
    if media is not None:
        return media, tree.read(media)
    bank = next((path for path in files if path.endswith(BANK)), None)
    return None if bank is None else _embedded(tree, bank, wwise_id)


def _embedded(tree, bank: str, wwise_id: int) -> tuple[str, bytes] | None:
    try:
        listing = banks.bank_listing(tree.read(bank))
    except (bnk.CBnkError, OSError):  # a bank that is damaged or cannot be read
        return None
    sounds, _exact = banks.event_sounds(listing, wwise_id)
    for sound in sounds:
        media = sound.media if isinstance(sound, banks.SBankSound) else sound
        if media in listing.media:
            return f"{media}{MEDIA}", listing.embedded(media)
    return None
