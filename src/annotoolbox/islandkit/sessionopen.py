"""Opening an island for the window: its data and its edit session, made off the window's thread (plain rules,
no Qt)."""

from __future__ import annotations

from ..islands import islandedits
from ..islands.editmodel import game_of
from .editsession import CEditSession

SLOT_GAMES = ("anno117", "anno1800")  # the games whose islands the Slots tab lists (their slot assets: ``slotkinds``)


def open_session(editor, island_info: dict) -> tuple:
    """(editor, island, session): the opened island's data and its edit session, made off the window's thread when
    the island is large (``workbench.CMainWindow._load``)."""

    island = editor.island_data()
    note = islandedits.note(getattr(editor, "m_edits_path", None))  # a newer Toolbox's edit file: shown, never saved
    island["edit_note"] = note
    island["readonly"] = not island_info.get("editable", True) or bool(
        note
    )  # the app decides (the island's JSON is cached)
    session = CEditSession(island, editor.edits(), is_readonly=island["readonly"])
    session.finish_loading()
    prime = getattr(editor, "slot_assets", None)
    if prime is not None and game_of(island, kind=str(island_info.get("kind", ""))) in SLOT_GAMES:
        try:  # the Slots list reads the game's asset files: here, not on the window's thread
            prime()
        except Exception:  # the list says why itself when it asks again
            pass
    return editor, island, session
