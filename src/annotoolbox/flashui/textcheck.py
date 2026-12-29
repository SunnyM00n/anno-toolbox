"""The game-text tools' logic without Qt: the text of an id as it is now, why a text cannot be written, where else a
text is used, and the rows of the dock's two lists.

``textdock`` keeps the widgets and the window's undo; it asks these for the facts. docs/apps/ui-editor.md,
"Texts of the game".
"""

from __future__ import annotations

from dataclasses import dataclass

from ..infra.i18n import N_, tr
from ..othergames.installs import GAMES
from . import gametexts

SHOWN_MOVIES = 6  # the other movies a note names before it counts the rest
LIST_TEXT_CHARACTERS = 120
KINDS = {
    gametexts.LINE: N_("ui.game_text_kind_text"),
    gametexts.DEFAULT_LINE: N_("ui.game_text_kind_default"),
    gametexts.TOOLTIP: N_("ui.game_text_kind_tooltip"),
    gametexts.DATA: N_("ui.field_kind_data"),
    gametexts.SCREEN: N_("ui.field_kind_screen"),
    gametexts.FIXED: N_("ui.field_kind_fixed"),
}


@dataclass(frozen=True)
class SListRow:
    """One row of a dock list: its cells and, for a text row, the id a click picks ("" where the id has no text)."""

    cells: tuple[str, ...]
    picks: str = ""


def one_line(text: str) -> str:
    """A text on one line, cut to what a list cell shows."""
    return " ".join(text.split())[:LIST_TEXT_CHARACTERS]


def shown(texts, lines: dict, key: str) -> str | None:
    """The text of an id as it is now: the project's line (``lines``, by language), else the game's; None where
    neither has one."""
    if texts is None:
        return None
    line = lines.get(texts.language, {}).get(key)
    return line if line is not None else texts.texts.get(key)


def why_not(game: str, has_host: bool, is_available: bool, found) -> str:
    """Why a text of ``game`` cannot be written here; empty where it can. A line of this game's texts is kept by a
    project for this game only: the build of another game's project would never write it. ``found`` is the open
    project (None: none), ``has_host`` whether the Toolbox's window is there, ``is_available`` whether the texts
    app can write."""
    if not has_host or not is_available:
        return tr("ui.game_text_needs_texts_app")
    if found is None or not found.defined:
        return tr("ui.game_text_no_project", game=GAMES[game].name)
    if found.game != game:
        theirs = GAMES[found.game].name if found.game in GAMES else found.game
        return tr("ui.game_text_other_project", game=GAMES[game].name, theirs=theirs)
    return ""


def used_note(store, texts, key: str) -> str:
    """Where else the text ``key`` is used, as far as the editor knows."""
    if store is None or texts is None:
        return ""
    users = store.users(key)
    if users is None:
        parts = [tr("ui.game_text_users_pending")]
    else:
        others = [path.rsplit("/", 1)[-1] for path in users if path != texts.path]
        more = f" (+{len(others) - SHOWN_MOVIES})" if len(others) > SHOWN_MOVIES else ""
        parts = [
            tr("ui.game_text_also_in", movies=", ".join(others[:SHOWN_MOVIES]) + more)
            if others
            else tr("ui.game_text_no_other_movie")
        ]
    inserted = len(store.m_table.named_by(texts.language, key))
    if inserted:
        parts.append(tr("ui.game_text_inserted_by", count=inserted, id=key))
    return " ".join(parts)


def line_rows(texts, lines: dict) -> list[SListRow]:
    """The rows of the Texts list: id, kind, where, and the text as it is now."""
    rows = []
    for use in texts.needs.lines if texts is not None else ():
        text = shown(texts, lines, use.key)
        words = one_line(text) if text is not None else tr("ui.game_text_missing")
        where = f"{use.owner.rsplit('::', 1)[-1]}.{use.instance}"
        rows.append(SListRow((use.key, tr(KINDS[use.kind]), where, words), use.key if text is not None else ""))
    return rows


def field_rows(texts) -> list[SListRow]:
    """The rows of the Data fields list: name, kind, type, default (with the text it names) and owner."""
    found = texts.texts if texts is not None else {}
    rows = []
    for one in texts.fields if texts is not None else ():
        named = found.get(one.default_id) if one.default_id else None
        default = f"{one.default}  ({one_line(named)})" if named else one.default
        rows.append(SListRow((one.name, tr(KINDS[one.kind]), one.type_name, default, one.owner.rsplit("::", 1)[-1])))
    return rows
