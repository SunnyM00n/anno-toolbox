"""What every fill plan reads and the few things two of them do: ``SPlanInput`` (data, state) and number formats.

A plan is a function ``(SPlanInput) -> list[SFill]``; ``registry`` names which dialog each one fills.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..values import ESource, SFill, placeholder
from ..valuesdata import CGameData
from ..valuesstate import SGameState


@dataclass(frozen=True)
class SPlanInput:
    data: CGameData
    state: SGameState
    language: str = "ger"

    def number(self, value: int, is_signed: bool = False) -> str:
        """A whole number as the game groups it: thousands by "." in German, "," elsewhere [I]."""
        grouped = f"{value:+,}" if is_signed else f"{value:,}"
        return grouped.replace(",", ".") if self.language == "ger" else grouped

    def from_state(self, window: str, value: object, text: str | None = None, note: str = "") -> SFill:
        """The window's text from a state value; a placeholder when the state does not know it."""
        if value is None:
            return placeholder(window, "TEXT", note or "no state gives it")
        return SFill(window, "TEXT", str(value) if text is None else text, self.state.source, note=note)

    def data_text(self, window: str, ident: int, note: str = "") -> SFill:
        return SFill(window, "TEXTGUID", ident, ESource.GAME_DATA, note=note)
