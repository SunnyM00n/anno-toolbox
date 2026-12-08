"""The fill plan of the open quest's panel in the news column (``newsmenu``; docs/ui/2070/quests.md, "The open
quest's panel").

``fill`` is the entry; ``markup`` composes the label's rich text.
"""

from __future__ import annotations

from ..values import INFERRED, SFill, shown
from .planinput import SPlanInput

LABEL = "QUEST_LABEL0"


def markup(category: str, title: str, text: str, goals: list[str], story: str, sender: int | None = None) -> str:
    """The panel's text from the style sheet's quest classes; a goal is ``state:words``."""
    items = "".join(
        f'<li class="questinfostate-{state}">{words}</li>'
        for state, _, words in (goal.partition(":") for goal in goals)
    )
    body = f'<p class="questinfo">{text}</p>' if text else ""
    body += f'<ul class="questinfo-list">{items}</ul>' if items else ""
    words = f"<queststory>{story}</queststory>" if story else ""
    if words and sender is not None:
        picture = (
            f'<td class="questsendericoncolumn"><icon class="questsendericon" type="autosize" guid="{sender}"/></td>'
        )
        words = f"<table><tr>{picture}<td>{words}</td></tr></table>"
    body += words
    head = f'<headercategory>{category}</headercategory><br/><span class="questname">{title}</span>'
    return f'<div class="questheader">{head}</div><div class="questbody">{body}</div>'


def fill(plan: SPlanInput) -> list[SFill]:
    state = plan.state
    if not state.quest_title:
        return []
    words = markup(
        state.quest_category,
        state.quest_title,
        state.quest_text,
        state.quest_goals or [],
        state.quest_story,
        state.quest_sender,
    )
    return [
        SFill(LABEL, "TEXT", words, state.source, INFERRED, "the open quest, composed by the sheet's classes"),
        shown(LABEL, True, state.source, INFERRED, "a quest tab is open"),
    ]
