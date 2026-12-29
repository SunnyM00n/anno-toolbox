"""Plays the sounds Play mode hears (Qt): ``CSoundPlayer(window).play(ctx, event)`` finds the first clip of the sound's
event in the game's banks and decodes it off the window's thread (the first call reads every bank), then hands it to the
suite's clip player. A sound the data names but no bank holds, a clip the editor cannot decode and a missing audio
module each say so in the status bar; nothing plays silently wrong. docs/apps/ui-editor.md "Info tips and sounds in Play mode".
"""

from __future__ import annotations

import shiboken6

from ..infra.i18n import tr
from ..paths import cache_dir
from ..suite.widgets.clipplayer import CClipPlayer
from ..uiengine.components import sound

FOLDER = "ui-sounds"  # under the cache folder: the decoded clips, one per content


class CSoundPlayer:
    """The player of one UI window; ``m_is_on`` is the View switch (off: sounds are listed, not played)."""

    def __init__(self, window) -> None:
        self.m_window = window
        self.m_player = CClipPlayer(window)
        self.m_is_on = False

    def play(self, ctx, event: sound.SSoundEvent) -> None:
        """Play ``event``'s clip when the switch is on; say why when it cannot."""
        if not self.m_is_on or ctx is None:
            return
        name = event.name or str(event.guid)
        if event.wwise_id <= 0:
            self._say(tr("ui.play_sound_cannot", name=name, reason=tr("ui.play_sound_no_event")))
            return
        tree, folder = ctx.m_files.m_tree, cache_dir() / FOLDER

        def work():
            found = sound.clip_of(tree, event.wwise_id)
            if found is None:
                return tr("ui.play_sound_cannot", name=name, reason=tr("ui.play_sound_no_clip"))
            return CClipPlayer.prepare(found[0], found[1], folder)

        self.m_window.m_background.run(
            work, lambda result: self._done(name, result), self.m_window.m_is_layout_synchronous
        )

    def _done(self, name: str, result) -> None:
        if not shiboken6.isValid(self.m_window):  # the window closed while the clip was being made
            return
        if isinstance(result, Exception):
            self._say(tr("ui.play_sound_cannot", name=name, reason=str(result)))
        elif isinstance(result, str):  # the sentence that says why the clip cannot be played
            self._say(result)
        else:
            try:
                self.m_player.start(result)
            except ImportError as error:  # the audio module of Qt is not installed
                self._say(tr("ui.play_sound_cannot", name=name, reason=str(error)))

    def _say(self, text: str) -> None:
        self.m_window.statusBar().showMessage(text)
