"""The fill plan of the loading screen (``loading_screen``): the progress bar or, when ready, the start button, and the
tip (docs/ui/2070/front-end.md, "Loading screen").

``fill`` is the entry; it is the single-player screen, without the other players' bars.
"""

from __future__ import annotations

from ..values import FILES, INFERRED, ESource, SFill, placeholder, shown
from .planinput import SPlanInput

BAR = "PROGRESS_CONTAINER/LOADING_PROGRESSBAR"
BAR_MOST = 2000  # the bar's MAXVALUE in the dialog [F]
NOT_ALONE = ("MULTIPLAYERINFO", "MAIN_MENU_BUTTON_PANEL", "REPEAT_INTRO")  # not on a single player's screen [I]


def fill(plan: SPlanInput) -> list[SFill]:
    percent = plan.state.loading_percent
    if percent is None:
        return [placeholder(BAR, "CURRENTVALUE", "how far the game has loaded (state field 'loading_percent')")]
    source = plan.state.source
    is_ready = percent >= 100
    out = [shown(window, False, ESource.STORED, INFERRED, "a single player's screen") for window in NOT_ALONE]
    out += [
        shown(BAR, not is_ready, source, INFERRED, "the bar while loading"),
        shown("START_MISSION_PANEL", is_ready, source, INFERRED, "the start button when ready"),
        SFill(BAR, "CURRENTVALUE", min(percent, 100) * BAR_MOST // 100, source, FILES, "the progress"),
    ]
    if plan.state.loading_text:
        out.append(plan.from_state(f"{BAR}/LOADING_PROGRESSBAR_TEXT", plan.state.loading_text, None, "the line"))
    if plan.state.tip:
        out.append(plan.from_state("TIPCONTAINER/TIPLABEL", plan.state.tip, None, "the tip"))
    return out
