"""The info tip the pointer shows in Play mode and in the design view: the one tip the widgets under it ask for
(``infotiparea.request``) built from the game's definition (``infotips.card``). With no UI tip the game shows the tip of
the hovered world object; the preview has none, so a widget marker's object gives a name line as a stand-in
(``interactions.lines``). ``shown_tip`` is the entry; ``playmode`` draws the result and ``infotipplace.position`` puts
it. The game shows the tip in the frame the pointer is over it, with no rest time (any delay is the tip scene's own
data: its tweens were checked 2026-12-06, none gates the showing). docs/ui/117/tooltips.md "The infotip in the preview".
"""

from __future__ import annotations

from .. import infotips, playinput
from . import infotiparea, interactions
from . import interaction as ids


def shown_tip(ctx, frame, session: interactions.SSession, under: list) -> infotips.SShown | None:
    """The tip for the widgets ``under`` the pointer in ``frame``, None where nothing asks for one."""
    asked, is_blocked = infotiparea.request(
        interactions.holders(ctx, frame, session, ids.INFO_TIP),
        interactions.holders(ctx, frame, session, ids.INFO_TIP_AREA),
        interactions.holders(ctx, frame, session, playinput.BLOCKER),
        under,
    )
    if is_blocked:
        return None
    if asked is not None:
        found = infotips.card(ctx, asked)
        return infotips.SShown(found, asked) if found is not None else None
    rows = tuple(infotips.SRow("paragraph", text) for text in interactions.lines(ctx, under))
    return infotips.SShown(infotips.SCard(rows, min_width=infotips.min_width(ctx)), None) if rows else None
