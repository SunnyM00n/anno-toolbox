"""The pad's components, for the preview's pad mode (View > Arrow keys as the D-pad; the files that gate on
``IsGamepadModeActive`` already follow ``previewdefaults``): ``GamepadButtonPrompt`` (a button prompt with a text),
``GamepadCursor`` (the cursor's state over a widget) and ``InputGamepad`` (a widget that consumes the pad's events).
docs/ui/117/components.md "Interaction". The game takes the first ``GamepadButtonPrompt`` with ``ShowPrompt`` set
from the focused widget outwards; the cursor widget looks at the widget under its own place for one with a mouse
handler. ``ConsumeGamepadEvents`` is stored data whose reader is not known: a widget that sets it keeps the D-pad
from moving the focus on [I]. ``ButtonFeedback`` is the key of the prompt's entry in the pad's hint strip [E] (that
it says which button or action it shows is inferred [I]; no rumble): ``feedback`` gives it for the status line.
"""

from __future__ import annotations

from .interaction import below, is_true, value

PROMPT, CURSOR, INPUT = "3ca97be1", "dba862f1", "f9064a8f"
SHOW, FEEDBACK, TEXT = 0x7950C964, 0x77C70FB8, 0x7348E174
STATE, CONSUME = 0x7922108F, 0x77BDDEAE
DEFAULT, INTERACTIVE, DISABLED = 0x59267FFB, 0x57866059, 0x5E20ED78  # halo.GamepadCursorState
PROMPT_WIDGET = "ac1cec27"  # the GamepadButtonPrompt widget type; its ``Trigger`` is the press
TRIGGER = 0x39221C85


def is_shown(hit, uid: int) -> bool:
    """Whether the component's prompt is to be used (its ``ShowPrompt`` is set)."""
    return is_true(hit, uid, SHOW, False)


def text_id(hit, uid: int) -> str:
    """The line of the prompt as a text id, empty for none (``TextGuid`` 0)."""
    found = value(hit, uid, TEXT, 0)
    return str(int(found)) if isinstance(found, int) and not isinstance(found, bool) and found > 0 else ""


def feedback(hit, uid: int) -> int:
    """The prompt's ``ButtonFeedback`` (an enum value, 0 where there is none): the key of its entry in the pad's hint
    strip; which button or action that names is inferred [I]."""
    found = value(hit, uid, FEEDBACK, 0)
    return found if isinstance(found, int) and not isinstance(found, bool) and found > 0 else 0


def prompt_for(prompts: list, focus: tuple):
    """The (hit, uid) of the prompt the pad shows for the widget at ``focus``: the first one with ``ShowPrompt`` set from
    that widget outwards (its own, then its ancestors'); None where there is none."""
    around = [(hit, uid) for hit, uid in prompts if below(focus, hit.trail) and is_shown(hit, uid)]
    return max(around, key=lambda found: len(found[0].trail), default=None)


def cursor_state(under: list, mouse_enabled) -> int:
    """The state of a cursor whose place has the widgets ``under`` it (topmost last): ``Interactive`` over a widget with
    an enabled mouse handler, ``InteractiveButDisabled`` over a disabled one, else ``Default``.
    ``mouse_enabled(hit)``: None for a widget without a mouse handler, else whether it is enabled."""
    for hit in reversed(under):
        enabled = mouse_enabled(hit)
        if enabled is not None:
            return INTERACTIVE if enabled else DISABLED
    return DEFAULT


def consumes(hit, uid: int) -> bool:
    """Whether the widget swallows the pad's events (``ConsumeGamepadEvents``, off by default [I])."""
    return is_true(hit, uid, CONSUME, False)
