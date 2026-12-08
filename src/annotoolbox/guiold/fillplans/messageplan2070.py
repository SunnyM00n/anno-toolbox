"""The fill plan of a character's message box (``thirdpartymessage``; docs/ui/2070/quests.md, "A character's
message").

``fill`` is the entry.
"""

from __future__ import annotations

from ..values import FILES, INFERRED, ESource, SFill, placeholder, shown
from .planinput import SPlanInput

TEXT = "THIRDPARTY_MESSAGE_TEXT"
# the neutral harbour's pieces in the head: a plain message has none [I]
HARBOUR_HEAD = (
    "CREDITS_PANEL",
    "BLACKMARKET_TIMER_PANEL",
    "LARGE_STOCK",
    "TOGGLE_CITY_STATISTICS_BUTTON",
    "DIPLOMACY_MENU_BUTTON",
)
NOT_A_MESSAGE = ("D_RESIDENCE_PANEL", "B_CARGO_PANEL", "CITY_STATISTICS", "BUY_CITY_BUTTON_OFFSET")
ALL_BUTTONS = tuple(
    f"THIRDPARTY_{name}"
    for name in (
        "MESSAGE_YES",
        "CITY_SHARE_YES",
        "BUY_CITY_YES",
        "BUY_CITY_NO",
        "BUY_CITY_QUESTION",
        "MESSAGE_NO",
        "CITY_SHARE_NO",
        "MESSAGE_CLOSE",
        "MESSAGE_DETAILS",
    )
)


def fill(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    if not state.message and not state.speaker_name:
        return [placeholder(TEXT, "TEXT", "what the character says (state field 'message')")]
    out = [shown(name, False, ESource.STORED, INFERRED, "not on a plain message") for name in HARBOUR_HEAD]
    out += [shown(name, False, ESource.STORED, INFERRED, "not on a plain message") for name in NOT_A_MESSAGE]
    if state.message:
        out.append(plan.from_state(TEXT, state.message, None, "the message"))
    else:
        out.append(shown("C_MESSAGEBOX", False, state.source, INFERRED, "a greeting without a line"))
    out.append(plan.from_state("NAME_LABEL", state.speaker_name or None, None, "the speaker (state 'speaker_name')"))
    if state.speaker is not None:
        out.append(
            SFill("RESIDENT_MOOD_ICON", "ICONGUID", state.speaker, state.source, INFERRED, "the speaker's emblem")
        )
        out.append(shown("RESIDENT_MOOD_ICON", True, state.source, INFERRED, "a speaker has an icon"))
    if state.buttons is not None:
        wanted = {f"THIRDPARTY_MESSAGE_{name.upper()}" for name in state.buttons}
        out += [shown(name, name in wanted, state.source, FILES, "the message's buttons") for name in ALL_BUTTONS]
    return out
