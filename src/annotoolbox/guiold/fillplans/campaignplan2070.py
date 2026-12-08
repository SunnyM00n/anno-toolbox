"""The fill plan of the campaign's mission title banner (``campaign_title``; docs/ui/2070/quests.md, "The small ones").

``fill_title`` is the entry.
"""

from __future__ import annotations

from ..values import FILES, SFill, placeholder
from .planinput import SPlanInput

HEADLINE = 3000001  # "Mission [CURRENT_MISSION_ID]": the text the mission scripts show the banner with [F]


def fill_title(plan: SPlanInput) -> list[SFill]:
    number, name = plan.state.mission_number, plan.state.mission_guid
    if number is None or name is None:
        why = "which mission starts (state fields 'mission_number' and 'mission_guid')"
        return [placeholder("TITLE", "TEXT", why), placeholder("SUBTITLE", "TEXT", why)]
    headline = plan.data.text(HEADLINE).replace("[CURRENT_MISSION_ID]", str(number))
    return [
        SFill("TITLE", "TEXT", headline, plan.state.source, FILES, "the mission's number"),
        SFill("SUBTITLE", "TEXTGUID", name, plan.state.source, FILES, "the mission's name"),
    ]
